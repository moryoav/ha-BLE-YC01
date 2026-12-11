"""Maintain one Bluetooth connection independently of measurement polling."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from contextlib import suppress

from bleak import BleakClient, BleakError
from bleak.backends.device import BLEDevice
from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback

from .BLE_YC01 import YC01BluetoothDeviceData, YC01Device
from .const import CONF_RETAINED_PROXY

_LOGGER = logging.getLogger(__name__)
RECONNECT_DELAY = 5
CONNECT_TIMEOUT = 20
READ_TIMEOUT = 20
DISCONNECT_TIMEOUT = 10
RETAINED_ADDRESS_TYPE = "retained_address_type"


class YC01Connection:
    """Own a persistent client and serialize reads, reconnects, and cleanup."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        state_changed: Callable[[], None],
        recovery_read_finished: Callable[[YC01Device | Exception], None],
    ) -> None:
        self.hass = hass
        self.entry = entry
        self.address = entry.unique_id
        assert self.address is not None
        self._state_changed = state_changed
        self._recovery_read_finished = recovery_read_finished
        self._parser = YC01BluetoothDeviceData(_LOGGER)
        self._client: BleakClient | None = None
        self._retained_proxy: str | None = None
        self._ready = False
        self._closing = False
        self._lock = asyncio.Lock()
        self._disconnected = asyncio.Event()
        self._task: asyncio.Task | None = None

    @property
    def is_connected(self) -> bool:
        """Return whether a usable connection is currently held."""
        return bool(
            not self._closing
            and self._ready
            and self._client is not None
            and self._client.is_connected
        )

    @callback
    def async_start(self) -> None:
        """Monitor the connection even when no measurements are requested."""
        if self._task is None and not self._closing:
            self._task = self.entry.async_create_background_task(
                self.hass,
                self._maintain_connection(),
                f"BLE-YC01 {self.address} connection",
            )

    @callback
    def _on_disconnect(self, client: BleakClient) -> None:
        """Notify listeners and wake the reconnect worker."""
        if client is self._client and not self._closing:
            self._ready = False
            self._disconnected.set()
            self._state_changed()

    def _new_proxy_client(self) -> tuple[BleakClient, str, int] | None:
        """Use the opted-in proxy's current or already connected route."""
        if not (source := self.entry.options.get(CONF_RETAINED_PROXY)):
            return None
        scanner = bluetooth.async_scanner_by_source(self.hass, source)
        if scanner is None or scanner.connector is None:
            return None
        allocations = scanner.get_allocations()
        held = allocations is not None and self.address in allocations.allocated
        if held and allocations.free == 0:
            # ESPHome's Bleak backend waits for a spare slot even to reclaim one.
            # Retry before creating a client, so cleanup cannot close the held link.
            raise BleakError(f"Waiting for a free slot on YC01 proxy {source}")
        for path in bluetooth.async_scanner_devices_by_address(
            self.hass, self.address, connectable=True
        ):
            if path.scanner is scanner and isinstance(path.ble_device.details, dict):
                device = path.ble_device
                address_type = device.details.get("address_type")
                if type(address_type) is int:
                    break
        else:
            # A connected meter can be silent longer than the advertisement cache.
            # Only build a route if this proxy reports a live slot for the meter.
            address_type = self.entry.data.get(RETAINED_ADDRESS_TYPE)
            if not held or type(address_type) is not int:
                return None
            device = BLEDevice(
                self.address, None, {"source": source, "address_type": address_type}
            )
        # Use the scanner's existing Bleak backend. The HA wrapper would pick
        # a route from advertisements again, overlooking a silent retained link.
        from habluetooth.wrappers import BleakClient as BackendBleakClient

        backend_factory = scanner.connector.client

        def create_backend(*args, **kwargs):
            return backend_factory(*args, **kwargs)

        client = BackendBleakClient(
            device,
            backend=create_backend,
            disconnected_callback=self._on_disconnect,
        )
        return client, source, address_type

    async def _connect_locked(self) -> BleakClient:
        """Reuse the current connection or establish one through a current adapter."""
        if self._closing:
            raise BleakError("YC01 connection is shutting down")
        if self.is_connected:
            assert self._client is not None
            return self._client

        # Release even a partially connected client before allocating another slot.
        await self._disconnect_locked()
        if self._closing:
            raise BleakError("YC01 connection is shutting down")
        self._disconnected.clear()
        self._retained_proxy = None
        if proxy_route := self._new_proxy_client():
            client, self._retained_proxy, address_type = proxy_route
        else:
            device = bluetooth.async_ble_device_from_address(
                self.hass, self.address, connectable=True
            )
            if device is None:
                raise BleakError(
                    f"No connectable adapter can reach YC01 {self.address}"
                )
            client = BleakClient(device, disconnected_callback=self._on_disconnect)
        self._client = client
        try:
            async with asyncio.timeout(CONNECT_TIMEOUT):
                await client.connect()
            if self._closing:
                raise BleakError("YC01 connection is shutting down")
            if not client.is_connected:
                raise BleakError("YC01 disconnected while connecting")
        except BaseException:
            # Also clean up an interrupted or timed-out connection attempt.
            await self._disconnect_locked()
            raise

        self._ready = True
        if proxy_route and self.entry.data.get(RETAINED_ADDRESS_TYPE) != address_type:
            self.hass.config_entries.async_update_entry(
                self.entry,
                data={**self.entry.data, RETAINED_ADDRESS_TYPE: address_type},
            )
        self._state_changed()
        _LOGGER.info("Connected to YC01 %s; keeping the connection open", self.address)
        return client

    async def async_read_data(self) -> YC01Device:
        """Read FF02 on the retained connection without disconnecting afterward."""
        async with self._lock:
            client = await self._connect_locked()
            try:
                return await self._read_locked(client)
            except (BleakError, TimeoutError, OSError):
                # Release the failed link so the connection worker can recover it.
                self._disconnected.set()
                await self._disconnect_locked()
                raise

    async def _read_locked(self, client: BleakClient) -> YC01Device:
        """Read one measurement frame with a bounded wait."""
        async with asyncio.timeout(READ_TIMEOUT):
            return await self._parser.update_device(client, self.address)

    async def _read_after_reconnect(self, client: BleakClient) -> None:
        """Attempt one recovery read while retaining a healthy connection."""
        try:
            data = await self._read_locked(client)
        except (BleakError, TimeoutError, OSError, ValueError) as err:
            self._recovery_read_finished(err)
        else:
            self._recovery_read_finished(data)

    async def _maintain_connection(self) -> None:
        """Reconnect immediately on disconnect and retry failed attempts every 5s."""
        failure_logged = False
        refresh_on_reconnect = True
        try:
            while not self._closing:
                try:
                    async with self._lock:
                        reconnecting = not self.is_connected
                        client = await self._connect_locked()
                        if (
                            reconnecting
                            and refresh_on_reconnect
                            and not self.entry.pref_disable_polling
                        ):
                            await self._read_after_reconnect(client)
                        # Let the next link settle if the recovery read lost this one.
                        refresh_on_reconnect = self.is_connected
                    failure_logged = False
                except Exception as err:
                    if not failure_logged:
                        _LOGGER.warning(
                            "Unable to keep YC01 %s connected: %s", self.address, err
                        )
                        failure_logged = True
                    else:
                        _LOGGER.debug("YC01 %s reconnect failed: %s", self.address, err)
                    await asyncio.sleep(RECONNECT_DELAY)
                    continue

                # The timeout checks local connection state; it does not read GATT.
                try:
                    async with asyncio.timeout(RECONNECT_DELAY):
                        await self._disconnected.wait()
                except TimeoutError:
                    pass
        finally:
            self._closing = True
            await self._close_client()

    async def _disconnect_locked(self) -> None:
        """Release the current client, retaining it if cleanup fails while connected."""
        self._ready = False
        self._state_changed()
        if (client := self._client) is None:
            return
        try:
            async with asyncio.timeout(DISCONNECT_TIMEOUT):
                await client.disconnect()
        except (BleakError, TimeoutError, OSError):
            if client.is_connected:
                raise
        self._client = None

    async def _close_client(self) -> None:
        """Bound shutdown cleanup and report an adapter that fails to disconnect."""
        try:
            async with self._lock:
                if (
                    self.hass.is_stopping
                    and self._ready
                    and self._retained_proxy
                    and self._retained_proxy
                    == self.entry.options.get(CONF_RETAINED_PROXY)
                    and self._client is not None
                    and self._client.is_connected
                ):
                    self._ready = False
                    self._client = None
                    return
                await self._disconnect_locked()
        except (BleakError, TimeoutError, OSError) as err:
            _LOGGER.warning(
                "Could not disconnect YC01 %s during shutdown: %s", self.address, err
            )

    async def async_stop(self) -> None:
        """Stop reconnecting and release the occupied proxy connection."""
        self._closing = True
        if self._task is not None:
            if not self._task.done():
                self._task.cancel()
            with suppress(asyncio.CancelledError):
                await self._task
            self._task = None
        await self._close_client()

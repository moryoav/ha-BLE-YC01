"""Expose the per-device polling interval to actions and dashboards."""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_POLL_INTERVAL,
    DEFAULT_POLL_INTERVAL,
    DOMAIN,
    MAX_POLL_INTERVAL,
    MIN_POLL_INTERVAL,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the polling interval setting to the existing YC01 device."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([YC01PollingInterval(entry, coordinator.connection.address)])


class YC01PollingInterval(NumberEntity):
    """Adjust the measurement interval independently of Bluetooth availability."""

    _attr_has_entity_name = True
    _attr_translation_key = "polling_interval"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_should_poll = False
    _attr_mode = NumberMode.BOX
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_native_min_value = MIN_POLL_INTERVAL
    _attr_native_max_value = MAX_POLL_INTERVAL
    _attr_native_step = 1
    _attr_icon = "mdi:timer-outline"

    def __init__(self, entry: ConfigEntry, address: str) -> None:
        """Use the same saved options as the integration's configuration flow."""
        self._entry = entry
        self._attr_unique_id = f"{address}_polling_interval"
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, address)}
        )

    async def async_added_to_hass(self) -> None:
        """Keep the entity in sync when configuration changes elsewhere."""
        await super().async_added_to_hass()
        self.async_on_remove(self._entry.add_update_listener(self._async_entry_updated))

    async def _async_entry_updated(
        self, hass: HomeAssistant, entry: ConfigEntry
    ) -> None:
        """Publish the saved interval."""
        self.async_write_ha_state()

    @property
    def native_value(self) -> int:
        """Return the interval in minutes, including the default for old entries."""
        return self._entry.options.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL)

    async def async_set_native_value(self, value: float) -> None:
        """Save whole minutes and let the existing options listener reschedule."""
        if not float(value).is_integer():
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_interval"
            )
        self.hass.config_entries.async_update_entry(
            self._entry,
            options={**self._entry.options, CONF_POLL_INTERVAL: int(value)},
        )

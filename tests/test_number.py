"""Exercise the polling interval through Home Assistant's number action."""

from datetime import timedelta

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er

from custom_components.ble_yc01.const import (
    CONF_POLL_INTERVAL,
    CONF_RETAINED_PROXY,
    DOMAIN,
    MAX_POLL_INTERVAL,
)

from .conftest import ADDRESS
from .test_connection import advance, drop, setup_entry


def interval_id(hass):
    """Find the number entity by its stable identity."""
    return er.async_get(hass).async_get_entity_id(
        "number", DOMAIN, f"{ADDRESS}_polling_interval"
    )


async def set_interval(hass, minutes):
    """Use the same action as a dashboard number input."""
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": interval_id(hass), "value": minutes},
        blocking=True,
    )


async def test_action_replaces_polling_schedule(hass, entry, transport, freezer):
    """Switch to one minute and back on the existing link."""
    proxy = "00:11:22:33:44:55"
    hass.config_entries.async_update_entry(entry, options={CONF_RETAINED_PROXY: proxy})
    coordinator = await setup_entry(hass, entry)
    client = transport.clients[0]
    registry = er.async_get(hass)
    entity_id = interval_id(hass)
    sensor_id = registry.async_get_entity_id("sensor", DOMAIN, f"{ADDRESS} _pH")
    assert (
        registry.async_get(entity_id).device_id
        == registry.async_get(sensor_id).device_id
    )
    state = hass.states.get(entity_id)
    assert state.state == "30"
    assert state.attributes["friendly_name"].endswith("Polling interval")
    assert state.attributes["unit_of_measurement"] == "min"
    assert state.attributes["mode"] == "box"

    await advance(hass, freezer, 20)
    await set_interval(hass, 1)
    assert entry.options == {CONF_RETAINED_PROXY: proxy, CONF_POLL_INTERVAL: 1}
    assert coordinator.update_interval == timedelta(minutes=1)
    assert hass.states.get(entity_id).state == "1"
    await advance(hass, freezer, 58)
    client.read_gatt_char.assert_awaited_once()
    await advance(hass, freezer, 3)
    assert client.read_gatt_char.await_count == 2

    await set_interval(hass, 30)
    await advance(hass, freezer, 1798)
    assert client.read_gatt_char.await_count == 2
    await advance(hass, freezer, 3)
    assert client.read_gatt_char.await_count == 3
    assert transport.factory.call_count == 1
    client.disconnect.assert_not_awaited()


async def test_interval_tracks_options_and_survives_reload(hass, entry, transport):
    """Keep the options form, action, and reloaded entry on the same value."""
    await setup_entry(hass, entry)
    entity_id = interval_id(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_POLL_INTERVAL: 90}
    )
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == "90"

    await set_interval(hass, 5)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["data_schema"]({})[CONF_POLL_INTERVAL] == 5
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == "5"
    assert hass.data[DOMAIN][entry.entry_id].update_interval == timedelta(minutes=5)


@pytest.mark.parametrize("value", [0, 1.5, float("nan"), MAX_POLL_INTERVAL + 1])
async def test_action_rejects_invalid_intervals(hass, entry, transport, value):
    """Leave the saved value and active schedule intact on invalid input."""
    coordinator = await setup_entry(hass, entry)
    with pytest.raises(ServiceValidationError):
        await set_interval(hass, value)
    assert CONF_POLL_INTERVAL not in entry.options
    assert hass.states.get(interval_id(hass)).state == "30"
    assert coordinator.update_interval == timedelta(minutes=30)


async def test_offline_interval_with_polling_disabled(hass, entry, transport, freezer):
    """Allow changes during a disconnect and respect disabled polling."""
    hass.config_entries.async_update_entry(entry, pref_disable_polling=True)
    coordinator = await setup_entry(hass, entry)
    transport.lookup.return_value = None
    drop(transport.clients[0])
    await hass.async_block_till_done()
    assert not coordinator.connection.is_connected

    await set_interval(hass, 1)
    assert hass.states.get(interval_id(hass)).state == "1"
    transport.lookup.return_value = transport.device
    await advance(hass, freezer, 6)
    assert coordinator.connection.is_connected
    await advance(hass, freezer, 61)
    transport.clients[1].read_gatt_char.assert_not_awaited()

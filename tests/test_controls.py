# ruff: noqa: F811
"""Tests for the settings of the web interface."""

from __future__ import annotations

import time
from dataclasses import replace
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import PropertyMock, patch

import pytest
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import Entity
from test_web import (
    CATALOGUE,
    CIRCUIT_ID,
    HEAT_PUMP_ID,
    WEB_ON,
    FakeWebClient,
    _async_setup,
    bus,  # noqa: F401
    fake_web,  # noqa: F401
    rubin,  # noqa: F401
)

from custom_components.kermi_xcenter.const import (
    CONF_WEB_CONTROLS,
    CONF_WEB_STATION,
    DOMAIN,
    WEB_STATION_INTERVAL,
)
from custom_components.kermi_xcenter.vendor.kermi_xcenter_modbus import web_client
from custom_components.kermi_xcenter.vendor.kermi_xcenter_modbus.web_client import (
    NULL_DEVICE_ID,
    WebDatapoint,
)
from custom_components.kermi_xcenter.vendor.kermi_xcenter_modbus.web_controls import (
    WEB_CONTROLS,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from modbus_connection.mock import MockModbusConnection
    from pytest_homeassistant_custom_component.common import MockConfigEntry


WEB_CONTROLS_ON = {**WEB_ON, CONF_WEB_CONTROLS: True, CONF_WEB_STATION: True}
VALUES = {
    "present": True,
    "whisper_mode": False,
    "fresh_water_setpoint": 45.0,
    "circulation_mode": 4,
    "circulation_minimum_temperature": 35.0,
    "heating_mode": 0,
    "offset_eco": -2.0,
    "offset_comfort": 2.0,
    "offset_normal": 0.0,
    "offset_custom": -5.0,
    "cooling_offset_eco": 2.0,
    "cooling_offset_normal": 0.0,
    "cooling_offset_comfort": -2.0,
    "cooling_offset_custom": 5.0,
    "fixed_heating_setpoint": 0.0,
    "fixed_cooling_setpoint": 20.0,
    "heating_enabled": True,
    "cooling_enabled": True,
    "hot_water_enabled": True,
    "heating_fault_setpoint": 27.0,
    "hot_water_fault_setpoint": 35.0,
    "heating_generator_comfort": False,
    "hot_water_generator_comfort": False,
    "heating_generator_on_fault": True,
    "hot_water_generator_on_fault": True,
    "heating_generator_pv": True,
    "hot_water_generator_pv": False,
    "heating_generator_pv_setpoint": 60.0,
    "hot_water_generator_pv_setpoint": 55.0,
    "pv_modulation": True,
    "pv_turn_on_power": 2500.0,
    "circulation_hysteresis": 3.0,
    "tapping_support": 1,
    "storage_layering": 1,
    "alarm_reset": False,
    "warning_reset": False,
}
# These can stop something or are the installer's choice.
DISABLED = {
    "heating_mode",
    "cooling_offset_eco",
    "cooling_offset_normal",
    "cooling_offset_comfort",
    "cooling_offset_custom",
    "fixed_heating_setpoint",
    "fixed_cooling_setpoint",
    "heating_enabled",
    "cooling_enabled",
    "hot_water_enabled",
    "heating_fault_setpoint",
    "hot_water_fault_setpoint",
    "heating_generator_comfort",
    "hot_water_generator_comfort",
    "heating_generator_on_fault",
    "hot_water_generator_on_fault",
    "storage_layering",
    "alarm_reset",
    "warning_reset",
}
CONTROLS = {control.key: control for control in WEB_CONTROLS}
MODULES = {
    "controller": (0, NULL_DEVICE_ID),
    "heat_pump": (97, HEAT_PUMP_ID),
    "storage_heating": (95, CIRCUIT_ID),
    "storage_hot_water": (95, "id-51"),
    "fresh_water": (104, "id-1"),
}


@pytest.fixture(autouse=True)
def controllable(rubin: type[FakeWebClient]) -> Any:
    """Have the controller list every setting, on top of the other values."""
    catalogue = {kind: list(CATALOGUE.get(kind, [])) for kind, _ in MODULES.values()}
    for key, control in CONTROLS.items():
        kind, device_id = MODULES[control.module]
        catalogue[kind].append(
            WebDatapoint(control.config_id, None, key, user_level_write=10)
        )
        rubin.values[(device_id, control.config_id)] = VALUES[key]
    with (
        patch.dict(CATALOGUE, catalogue),
        patch.object(web_client, "_CONFIRM_DELAYS", (0, 0)),
    ):
        yield rubin


def _entity(
    hass: HomeAssistant, entry: MockConfigEntry, platform: str, control: str
) -> er.RegistryEntry | None:
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        platform, DOMAIN, f"{entry.entry_id}_web_control_{control}"
    )
    return None if entity_id is None else registry.async_get(entity_id)


def _all_enabled() -> Any:
    """Enable every entity, as if done by hand."""
    return patch.object(
        Entity, "entity_registry_enabled_default", PropertyMock(return_value=True)
    )


async def _call(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    platform: str,
    control: str,
    service: str,
    **data: Any,
) -> str:
    entity_id = _entity(hass, entry, platform, control).entity_id
    await hass.services.async_call(
        platform, service, {"entity_id": entity_id, **data}, blocking=True
    )
    await hass.async_block_till_done()
    return hass.states.get(entity_id).state


async def test_no_settings_unless_allowed(
    hass: HomeAssistant,
    bus: MockModbusConnection,
    controllable: type[FakeWebClient],
) -> None:
    """With the web interface on but the option off, nothing can be changed."""
    entry = await _async_setup(hass, bus, WEB_ON)
    found = [
        item.unique_id
        for item in er.async_entries_for_config_entry(
            er.async_get(hass), entry.entry_id
        )
        if "web_control" in item.unique_id
    ]
    assert found == []
    assert not any(client.allow_writes for client in controllable.instances)
    with pytest.raises(HomeAssistantError):
        await entry.runtime_data.web.async_write_control("whisper_mode", value=True)
    assert controllable.written == []


async def test_settings_show_their_values(
    hass: HomeAssistant,
    bus: MockModbusConnection,
    controllable: type[FakeWebClient],
) -> None:
    """Every setting is on its device; reading writes nothing."""
    entry = await _async_setup(hass, bus, WEB_CONTROLS_ON)
    expected = {
        ("switch", "present"): "on",
        ("switch", "whisper_mode"): "off",
        ("number", "fresh_water_setpoint"): "45.0",
        ("number", "circulation_minimum_temperature"): "35.0",
        ("number", "offset_eco"): "-2.0",
        ("number", "offset_comfort"): "2.0",
        ("select", "circulation_mode"): "off",
        ("number", "offset_custom"): "-5.0",
        ("number", "pv_turn_on_power"): "2500.0",
        ("number", "circulation_hysteresis"): "3.0",
        ("number", "hot_water_generator_pv_setpoint"): "55.0",
        ("switch", "pv_modulation"): "on",
        ("switch", "heating_generator_pv"): "on",
        ("switch", "hot_water_generator_pv"): "off",
        ("switch", "tapping_support"): "on",
    }
    for (platform, control), state in expected.items():
        entity = _entity(hass, entry, platform, control)
        assert hass.states.get(entity.entity_id).state == state, control
    tap = _entity(hass, entry, "number", "fresh_water_setpoint")
    attributes = hass.states.get(tap.entity_id).attributes
    assert (attributes["min"], attributes["max"]) == (30, 60)
    # Every setting has an entity, and the riskier ones are enabled by hand.
    for control in CONTROLS:
        found = [
            entity
            for platform in ("button", "number", "select", "switch")
            if (entity := _entity(hass, entry, platform, control))
        ]
        assert len(found) == 1, control
        assert (found[0].disabled_by is not None) is (control in DISABLED), control
    assert controllable.written == []


@pytest.mark.parametrize(
    ("platform", "control", "service", "data", "written", "state"),
    [
        ("switch", "present", "turn_off", {}, False, "off"),
        ("switch", "whisper_mode", "turn_on", {}, True, "on"),
        ("number", "fresh_water_setpoint", "set_value", {"value": 50}, 50.0, "50.0"),
        ("number", "offset_eco", "set_value", {"value": -3}, -3.0, "-3.0"),
        (
            "select",
            "circulation_mode",
            "select_option",
            {"option": "temperature"},
            1,
            "temperature",
        ),
        ("switch", "tapping_support", "turn_off", {}, 0, "off"),
        ("switch", "hot_water_generator_pv", "turn_on", {}, True, "on"),
        ("number", "pv_turn_on_power", "set_value", {"value": 1800}, 1800, "1800.0"),
    ],
)
async def test_changing_a_setting(  # noqa: PLR0913
    hass: HomeAssistant,
    bus: MockModbusConnection,
    controllable: type[FakeWebClient],
    platform: str,
    control: str,
    service: str,
    data: dict[str, Any],
    written: Any,
    state: str,
) -> None:
    """The value is sent once and shown at once."""
    entry = await _async_setup(hass, bus, WEB_CONTROLS_ON)
    assert await _call(hass, entry, platform, control, service, **data) == state
    assert controllable.written == [(control, written)]


async def test_too_hot_is_refused(
    hass: HomeAssistant,
    bus: MockModbusConnection,
    controllable: type[FakeWebClient],
) -> None:
    """The controller would take 90 degrees; this does not."""
    entry = await _async_setup(hass, bus, WEB_CONTROLS_ON)
    with pytest.raises(ServiceValidationError):
        await _call(
            hass, entry, "number", "fresh_water_setpoint", "set_value", value=70
        )
    assert controllable.written == []


@pytest.mark.parametrize("failure", ["refuse_writes", "unreachable"])
async def test_a_failed_change_is_reported(
    hass: HomeAssistant,
    bus: MockModbusConnection,
    controllable: type[FakeWebClient],
    failure: str,
) -> None:
    """The caller gets an error, and the Modbus entities stay available."""
    entry = await _async_setup(hass, bus, WEB_CONTROLS_ON)
    setattr(controllable, failure, True)
    with pytest.raises(HomeAssistantError):
        await _call(hass, entry, "switch", "whisper_mode", "turn_on")
    await hass.async_block_till_done()
    assert controllable.written == []
    assert entry.runtime_data.last_update_success


async def test_fixed_heating_mode_needs_a_setpoint(
    hass: HomeAssistant,
    bus: MockModbusConnection,
    controllable: type[FakeWebClient],
) -> None:
    """Fixed at 0 degrees would stop the heating."""
    entry = await _async_setup(hass, bus, WEB_CONTROLS_ON)
    controllable.values[(CIRCUIT_ID, web_client.DP_FIXED_SETPOINT_HEATING)] = 0
    with pytest.raises(ServiceValidationError):
        await entry.runtime_data.web.async_write_control("heating_mode", 1)
    assert controllable.written == []


async def test_a_change_made_elsewhere_shows_up(
    hass: HomeAssistant,
    bus: MockModbusConnection,
    controllable: type[FakeWebClient],
) -> None:
    """A scene or the web page may change the same setting."""
    entry = await _async_setup(hass, bus, WEB_CONTROLS_ON)
    control = CONTROLS["fresh_water_setpoint"]
    controllable.values[("id-1", control.config_id)] = 48
    later = time.monotonic() + WEB_STATION_INTERVAL.total_seconds() + 1
    with patch.object(web_client, "time", SimpleNamespace(monotonic=lambda: later)):
        for _ in range(len(MODULES)):  # one device per refresh
            await entry.runtime_data.web.async_refresh()
    await hass.async_block_till_done()
    entity = _entity(hass, entry, "number", "fresh_water_setpoint")
    assert hass.states.get(entity.entity_id).state == "48.0"


async def test_a_setting_the_login_may_not_change_is_left_out(
    hass: HomeAssistant, bus: MockModbusConnection
) -> None:
    """No switch that could only ever fail."""
    whisper = CONTROLS["whisper_mode"].config_id
    listing = [
        replace(item, user_level_write=30) if item.config_id == whisper else item
        for item in CATALOGUE[97]
    ]
    with patch.dict(CATALOGUE, {97: listing}):
        entry = await _async_setup(hass, bus, WEB_CONTROLS_ON)
    assert _entity(hass, entry, "switch", "whisper_mode") is None
    assert _entity(hass, entry, "switch", "present") is not None


async def test_a_rejected_password_is_not_tried_again(
    hass: HomeAssistant,
    bus: MockModbusConnection,
    controllable: type[FakeWebClient],
) -> None:
    """Logging in with a wrong password again could lock the account."""
    entry = await _async_setup(hass, bus, WEB_CONTROLS_ON)
    controllable.password = "changed"  # noqa: S105 - not a real password
    await entry.runtime_data.web.async_refresh()
    calls = [list(client.calls) for client in controllable.instances]
    with pytest.raises(HomeAssistantError):
        await entry.runtime_data.web.async_write_control("whisper_mode", value=True)
    await hass.async_block_till_done()
    assert [client.calls for client in controllable.instances] == calls
    assert controllable.written == []


async def test_reset_button(
    hass: HomeAssistant,
    bus: MockModbusConnection,
    controllable: type[FakeWebClient],
) -> None:
    """Enabled by hand, a press resets once and does not stay on."""
    with _all_enabled():
        entry = await _async_setup(hass, bus, WEB_CONTROLS_ON)
    entity_id = _entity(hass, entry, "button", "alarm_reset").entity_id
    await hass.services.async_call(
        "button", "press", {"entity_id": entity_id}, blocking=True
    )
    assert controllable.written == [("alarm_reset", True), ("alarm_reset", False)]


@pytest.mark.parametrize(
    ("key", "option", "unit", "register", "value"),
    [
        (
            "storage_heating_external_heat_generator_heating_mode",
            "heat_pump_only",
            50,
            201,
            1,
        ),
        (
            "storage_hot_water_external_heat_generator_hot_water_mode",
            "secondary_only",
            51,
            203,
            3,
        ),
        ("storage_heating_heating_circuit_operating_type", "off", 50, 154, 1),
    ],
)
async def test_modbus_selects(  # noqa: PLR0913
    hass: HomeAssistant,
    bus: MockModbusConnection,
    key: str,
    option: str,
    unit: int,
    register: int,
    value: int,
) -> None:
    """They need no web interface, and write their own register only."""
    with _all_enabled():
        entry = await _async_setup(hass, bus, {})
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "select", DOMAIN, f"{entry.entry_id}_{key}"
    )
    assert hass.states.get(entity_id).state == "auto"
    written: list[Any] = []
    for address in (40, 50, 51):
        bus.for_unit(address).on_write(
            lambda event, address=address: written.append(
                (address, event.address, event.values)
            )
        )
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": entity_id, "option": option},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert written == [(unit, register, [value])]
    assert hass.states.get(entity_id).state == option


async def test_modbus_selects_only_where_served(
    hass: HomeAssistant, bus: MockModbusConnection
) -> None:
    """The hot water module has no heating circuit, and the other way round."""
    entry = await _async_setup(hass, bus, {})
    registry = er.async_get(hass)
    found = {
        item.unique_id.removeprefix(f"{entry.entry_id}_"): item.disabled_by is None
        for item in er.async_entries_for_config_entry(registry, entry.entry_id)
        if item.domain == "select"
    }
    assert found == {
        "storage_heating_external_heat_generator_heating_mode": True,
        "storage_hot_water_external_heat_generator_hot_water_mode": True,
        # May stop the heating.
        "storage_heating_heating_circuit_operating_type": False,
    }


async def test_disabled_settings_are_not_read(
    hass: HomeAssistant, bus: MockModbusConnection
) -> None:
    """Exactly the settings disabled by default are left out."""
    entry = await _async_setup(hass, bus, WEB_CONTROLS_ON)
    await entry.runtime_data.web.async_refresh()
    assert entry.runtime_data.web._web.skip_controls == DISABLED  # noqa: SLF001

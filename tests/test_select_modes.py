"""Climate fan and swing modes linked to input_select entities."""

import pytest
import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.dualmode_generic.schema import COMMON_SCHEMA, ThermostatConfig

from .common import async_call, async_setup_thermostat, thermostat

FAN_MODE = "input_select.fan_mode"
SWING_MODE = "input_select.swing_mode"
SWING_HORIZONTAL_MODE = "input_select.swing_horizontal_mode"


async def _async_setup_mode_helpers(hass: HomeAssistant) -> None:
    """Set up input_select entities used as climate mode sources."""
    assert await async_setup_component(
        hass,
        "input_select",
        {
            "input_select": {
                "fan_mode": {"options": ["auto", "low", "high"]},
                "swing_mode": {"options": ["off", "vertical", "both"]},
                "swing_horizontal_mode": {"options": ["off", "left", "right"]},
            }
        },
    )


async def test_modes_follow_input_selects_and_climate_services(hass: HomeAssistant) -> None:
    """Climate attributes mirror helper states and climate services select options."""
    await _async_setup_mode_helpers(hass)
    await async_setup_thermostat(
        hass,
        fan_mode_entity=FAN_MODE,
        swing_mode_entity=SWING_MODE,
        swing_horizontal_mode_entity=SWING_HORIZONTAL_MODE,
    )

    attributes = thermostat(hass).attributes
    assert attributes["fan_mode"] == "auto"
    assert attributes["fan_modes"] == ["auto", "low", "high"]
    assert attributes["swing_mode"] == "off"
    assert attributes["swing_modes"] == ["off", "vertical", "both"]
    assert attributes["swing_horizontal_mode"] == "off"
    assert attributes["swing_horizontal_modes"] == ["off", "left", "right"]

    await async_call(hass, "set_fan_mode", fan_mode="high")
    await async_call(hass, "set_swing_mode", swing_mode="vertical")
    await async_call(hass, "set_swing_horizontal_mode", swing_horizontal_mode="right")

    assert hass.states.is_state(FAN_MODE, "high")
    assert hass.states.is_state(SWING_MODE, "vertical")
    assert hass.states.is_state(SWING_HORIZONTAL_MODE, "right")
    assert thermostat(hass).attributes["fan_mode"] == "high"
    assert thermostat(hass).attributes["swing_mode"] == "vertical"
    assert thermostat(hass).attributes["swing_horizontal_mode"] == "right"


async def test_input_select_external_change_updates_climate(hass: HomeAssistant) -> None:
    """External helper changes refresh the climate mode attributes."""
    await _async_setup_mode_helpers(hass)
    await async_setup_thermostat(hass, swing_mode_entity=SWING_MODE)

    await hass.services.async_call(
        "input_select",
        "select_option",
        {"entity_id": SWING_MODE, "option": "both"},
        blocking=True,
    )
    await hass.async_block_till_done()

    assert thermostat(hass).attributes["swing_mode"] == "both"


def test_yaml_fan_mode_helper_cannot_combine_with_fan_with() -> None:
    """The input_select and fan_with cannot both own the climate fan selector."""
    config = COMMON_SCHEMA(
        {
            "target_sensor": "sensor.temperature",
            "heater": "switch.heater",
            "fan": "switch.fan",
            "fan_mode_entity": FAN_MODE,
            "fan_with": ["heater"],
        }
    )

    with pytest.raises(vol.Invalid, match="fan_mode_entity"):
        ThermostatConfig.from_yaml(config)


def test_yaml_mode_helpers_must_be_input_select_entities() -> None:
    """YAML mode helpers are restricted to input_select entities."""
    with pytest.raises(vol.Invalid):
        COMMON_SCHEMA(
            {
                "target_sensor": "sensor.temperature",
                "heater": "switch.heater",
                "swing_mode_entity": "sensor.swing_mode",
            }
        )

"""Propane/butane blend correction and its config option."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest


def _convert(sensor_module, stub_types, entry, level_mm, temp_c=20):
    key = stub_types["DeviceKey"]
    value = stub_types["SensorValue"]
    entity_values = {
        key("tank_level", "dev1"): value(native_value=level_mm),
        key("reading_quality", "dev1"): value(native_value=100),
    }
    if temp_c is not None:
        entity_values[key("temperature", "dev1")] = value(native_value=temp_c)
    update = sensor_module.make_sensor_update_to_bluetooth_data_update(
        tank_range=sensor_module._get_tank_level_range(entry),
        top_mount=entry.get("top_mount", False),
        medium_type=entry.get("medium_type"),
        propane_preset=entry.get("tank_size"),
        tank_capacity=sensor_module._get_tank_capacity(entry),
        propane_mix=sensor_module._get_propane_mix(entry),
    )(
        stub_types["SensorUpdate"](
            entity_descriptions={},
            entity_values=entity_values,
            devices={"dev1": {}},
        )
    )
    return {k.key: v for k, v in update.entity_data.items()}


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        ({"tank_size": "9kg_za_v"}, 60),
        ({"tank_size": "3_7kg_nz_v"}, 60),
        ({"tank_size": "8_5kg_nz_v"}, 60),
        ({"tank_size": "12kg_il_v"}, 80),
        ({"tank_size": "20lb_v"}, 100),
        ({"tank_size": "custom"}, 100),
        ({}, 100),
        ({"tank_size": "9kg_za_v", "propane_mix": None}, 60),
        ({"tank_size": "9kg_za_v", "propane_mix": 100}, 100),
        ({"tank_size": "20lb_v", "propane_mix": 0}, 0),
        ({"tank_size": "custom", "medium_type": "fresh_water", "propane_mix": 60}, 100),
        ({"tank_size": "custom", "top_mount": True, "propane_mix": 60}, 100),
    ],
)
def test_effective_propane_mix(sensor_module, entry, expected):
    assert sensor_module._get_propane_mix(entry) == expected


def test_only_blend_regions_have_a_default(const_module):
    assert set(const_module.PRESET_PROPANE_MIX) == {
        size.value
        for size in const_module.TankSize
        if any(region in size.value for region in ("_za_", "_nz_", "_il_"))
    }


@pytest.mark.parametrize("temp_c", [-20, 0, 20, 40])
def test_pure_propane_speed_matches_library_coefficients(sensor_module, temp_c):
    """The scale is only valid if its baseline equals mopeka_iot_ble's."""
    raw = temp_c + 40
    library_mm_per_us = 0.573045 - 0.002822 * raw - 0.00000535 * raw**2
    speed = sensor_module._lpg_speed_of_sound(temp_c, 1.0)
    assert speed / 2000 == pytest.approx(library_mm_per_us, rel=1e-3)


@pytest.mark.parametrize(
    ("temp_c", "mix", "scale"), [(0, 60, 1.061), (20, 60, 1.088), (20, 80, 1.044)]
)
def test_level_scale(sensor_module, temp_c, mix, scale):
    assert sensor_module._propane_mix_level_scale(temp_c, mix) == pytest.approx(
        scale, abs=1e-3
    )


def test_blend_corrects_level_fill_and_volume(sensor_module, stub_types):
    data = _convert(sensor_module, stub_types, {"tank_size": "9kg_za_v"}, 150)
    assert data["tank_level"] == 163
    assert data["tank_level_percent"] == pytest.approx(49.6)
    assert data["tank_volume"] == pytest.approx(4.46)


def test_pure_propane_reading_is_unchanged(sensor_module, stub_types):
    entry = {"tank_size": "9kg_za_v", "propane_mix": 100}
    data = _convert(sensor_module, stub_types, entry, 150)
    assert data["tank_level"] == 150
    assert data["tank_level_percent"] == pytest.approx(44.4)


def test_level_is_corrected_without_a_fill_range(sensor_module, stub_types):
    entry = {"tank_size": "custom", "custom_tank_height": 0, "propane_mix": 60}
    data = _convert(sensor_module, stub_types, entry, 150)
    assert data["tank_level"] == 163
    assert "tank_level_percent" not in data


def test_missing_level_and_temperature_are_tolerated(sensor_module, stub_types):
    entry = {"tank_size": "9kg_za_v"}
    assert _convert(sensor_module, stub_types, entry, None)["tank_level"] is None
    data = _convert(sensor_module, stub_types, entry, 150, temp_c=None)
    assert data["tank_level"] == 163


@pytest.mark.parametrize(
    ("submitted", "stored"),
    [({"propane_mix": 70.0}, 70), ({"propane_mix": 0}, 0), ({}, None)],
)
def test_options_flow_stores_or_clears_mix(config_flow_module, submitted, stored):
    updated: list[dict] = []
    flow = config_flow_module.MopekaOptionsFlow()
    flow.config_entry = SimpleNamespace(data={"propane_mix": 50}, unique_id="AA:BB")
    flow.hass = SimpleNamespace(
        config_entries=SimpleNamespace(
            async_update_entry=lambda _entry, *, data: updated.append(data)
        )
    )
    flow.async_create_entry = lambda **kwargs: kwargs
    flow._medium_type = "propane"
    asyncio.run(
        flow.async_step_tank_config(user_input={"tank_size": "9kg_nz_v", **submitted})
    )
    assert updated[0]["propane_mix"] == stored


def test_setup_flow_carries_mix_to_custom_tank(config_flow_module):
    flow = config_flow_module.MopekaConfigFlow()
    flow._discovery_info = object()
    flow.async_show_form = lambda **kwargs: kwargs
    flow.async_create_entry = lambda **kwargs: kwargs

    form = asyncio.run(
        flow.async_step_tank_config({"tank_size": "custom", "propane_mix": 60})
    )
    assert form["step_id"] == "custom_height"
    result = asyncio.run(
        flow.async_step_custom_height({"custom_tank_height": 300, "tank_capacity": 9})
    )
    assert result["data"]["propane_mix"] == 60


def test_reconfigure_stores_mix(config_flow_module):
    flow = config_flow_module.MopekaConfigFlow()
    flow._get_reconfigure_entry = lambda: SimpleNamespace(data={}, unique_id="AA:BB")
    flow.async_update_and_abort = lambda _entry, *, data_updates: data_updates
    result = asyncio.run(
        flow.async_step_reconfigure_tank_config(
            {"tank_size": "12kg_il_v", "propane_mix": 75}
        )
    )
    assert result["propane_mix"] == 75

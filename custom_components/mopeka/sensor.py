"""Support for Mopeka sensors."""

from __future__ import annotations

import logging
import math
from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any, Final

from homeassistant.components.bluetooth.passive_update_processor import (
    PassiveBluetoothDataProcessor,
    PassiveBluetoothDataUpdate,
    PassiveBluetoothEntityKey,
    PassiveBluetoothProcessorEntity,
)
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfElectricPotential,
    UnitOfLength,
    UnitOfMass,
    UnitOfTemperature,
    UnitOfVolume,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.sensor import sensor_device_info_to_hass_device_info
from mopeka_iot_ble import SensorUpdate

from . import MopekaConfigEntry
from .const import (
    CAPACITY_UNIT_GALLONS,
    CAPACITY_UNIT_KILOGRAMS,
    CAPACITY_UNIT_LITERS,
    CONF_CUSTOM_TANK_HEIGHT,
    CONF_MEDIUM_TYPE,
    CONF_PROPANE_MIX,
    CONF_TANK_CAPACITY,
    CONF_TANK_CAPACITY_UNIT,
    CONF_TANK_SIZE,
    CONF_TOP_MOUNT,
    CONF_TOP_MOUNT_SENSOR_HEIGHT,
    DEFAULT_CUSTOM_TANK_HEIGHT,
    DEFAULT_MEDIUM_TYPE,
    DEFAULT_PROPANE_MIX,
    DEFAULT_TANK_CAPACITY,
    DEFAULT_TANK_CAPACITY_UNIT,
    DEFAULT_TOP_MOUNT_SENSOR_HEIGHT,
    HORIZONTAL_TANK_SIZES,
    IBC_TANK_SIZE_RANGES,
    TANK_SIZE_CAPACITIES,
    TANK_SIZE_RANGES,
    TANK_SIZE_RATED_KG,
    TANK_SIZE_RATED_LITERS,
    TankSize,
    default_propane_mix,
    normalize_tank_size,
)
from .device import device_key_to_bluetooth_entity_key

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 0

SENSOR_DESCRIPTIONS: dict[str, SensorEntityDescription] = {
    # Every entry below sets translation_key so its display name is sourced
    # from this integration's own strings.json/translations (sentence case,
    # consistent scheme), rather than the upstream mopeka_iot_ble library's
    # own (Title Case, non-localizable) name for the same raw sensor value.
    # See the entity_names construction below, which suppresses the library's
    # raw name for any key present in this dict so translation_key can apply.
    "accelerometer_x": SensorEntityDescription(
        key="accelerometer_x",
        translation_key="accelerometer_x",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    "accelerometer_y": SensorEntityDescription(
        key="accelerometer_y",
        translation_key="accelerometer_y",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    "battery": SensorEntityDescription(
        key="battery",
        translation_key="battery",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "battery_voltage": SensorEntityDescription(
        key="battery_voltage",
        translation_key="battery_voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    "medium_type": SensorEntityDescription(
        key="medium_type",
        translation_key="medium_type",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "propane_preset": SensorEntityDescription(
        key="propane_preset",
        translation_key="propane_preset",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    "reading_quality": SensorEntityDescription(
        key="reading_quality",
        translation_key="reading_quality",
        entity_category=EntityCategory.DIAGNOSTIC,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "signal_strength": SensorEntityDescription(
        key="signal_strength",
        translation_key="signal_strength",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    "tank_level": SensorEntityDescription(
        key="tank_level",
        translation_key="tank_level",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.MILLIMETERS,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "tank_level_percent": SensorEntityDescription(
        key="tank_level_percent",
        translation_key="tank_level_percent",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    "tank_volume": SensorEntityDescription(
        key="tank_volume",
        translation_key="tank_volume",
        native_unit_of_measurement=UnitOfVolume.GALLONS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    "temperature": SensorEntityDescription(
        key="temperature",
        translation_key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    ),
}

_TANK_LEVEL_PERCENT_KEY = "tank_level_percent"
_TANK_VOLUME_KEY = "tank_volume"
_MEDIUM_TYPE_KEY = "medium_type"
_PROPANE_PRESET_KEY = "propane_preset"

# Reading-quality threshold (percentage) below which the sensor is considered
# to be producing unreliable readings due to reflections in an empty tank.
# The mopeka_iot_ble library encodes quality as 0–3 raw stars stored as
# round(stars / 3 * 100) %: 0 % = 0 stars, 33 % = 1 star, 67 % = 2 stars,
# 100 % = 3 stars.  Values ≤ 33 % (0–1 stars) indicate a low-confidence read
# that is typically caused by acoustic reflections when the tank is empty.
_QUALITY_EMPTY_LATCH_THRESHOLD: Final[int] = 33


# Temperature assumed for the blend correction if an update carries none.
_REFERENCE_TEMPERATURE_C: Final = 20.0


def _lpg_speed_of_sound(temp_c: float, propane_fraction: float) -> float:
    """Return the speed of sound (m/s) in a liquid propane/butane blend.

    Same polynomial as the Mopeka app.  At propane_fraction=1 it equals the
    propane coefficients mopeka_iot_ble applies.
    """
    return (
        1040.71
        - 4.87 * temp_c
        - 137.5 * propane_fraction
        - 0.0107 * temp_c**2
        - 1.63 * temp_c * propane_fraction
    )


def _propane_mix_level_scale(temp_c: float, propane_mix: float) -> float:
    """Return the factor converting a pure-propane level to the blend's level."""
    return _lpg_speed_of_sound(temp_c, propane_mix / 100.0) / _lpg_speed_of_sound(
        temp_c, 1.0
    )


def _get_propane_mix(entry_data: Mapping[str, Any]) -> float:
    """Return the propane percentage used to correct this entry's level.

    100 (no correction) for non-propane media and top-mount sensors, whose
    echo travels through air.  Otherwise the configured mix, falling back to
    the regional default for the preset.
    """
    if entry_data.get(
        CONF_MEDIUM_TYPE, DEFAULT_MEDIUM_TYPE
    ) != DEFAULT_MEDIUM_TYPE or entry_data.get(CONF_TOP_MOUNT, False):
        return DEFAULT_PROPANE_MIX
    propane_mix = entry_data.get(CONF_PROPANE_MIX)
    if propane_mix is None:
        return default_propane_mix(entry_data.get(CONF_TANK_SIZE))
    return float(propane_mix)


def _circular_segment_fraction(h: float, diameter: float) -> float:
    """Return the volume fraction (0..1) of a horizontal cylinder filled to height *h*.

    Uses the circular segment area formula:
        A(h) = r² * arccos((r-h)/r) - (r-h) * sqrt(2rh - h²)
    where r = diameter / 2.  The fraction is A(h) / (π * r²).
    """
    r = diameter / 2.0
    if h <= 0.0:
        return 0.0
    if h >= diameter:
        return 1.0
    return (r**2 * math.acos((r - h) / r) - (r - h) * math.sqrt(2 * r * h - h**2)) / (
        math.pi * r**2
    )


def _get_tank_level_range(
    entry_data: Mapping[str, Any],
) -> tuple[float, float, bool, float | None] | None:
    """Return the (empty_mm, full_mm, is_horizontal, sensor_mount_height) range.

    Returns None when no percentage sensor should be shown:
    - No tank size configured (legacy/unconfigured entries).
    - Custom size with height set to 0 (user opted out).
    - A propane-only preset is selected with a non-propane medium type.

    The medium type selected in CONF_MEDIUM_TYPE (step 1 of setup) determines
    which acoustic coefficients mopeka_iot_ble applies when converting raw BLE
    data to mm.  This function enforces that constraint:

    Propane + propane preset  → TANK_SIZE_RANGES (propane coefficients, preset geometry).
    Propane + Custom  → user-supplied height as full level (propane coefficients
                        only — no other medium is permitted on this path).
    Any medium + IBC preset → IBC_TANK_SIZE_RANGES (medium's own acoustic coefficients,
                        vertical geometry).  Supports both bottom-mount and top-mount.
    Other medium + Custom → user-supplied height as full level (that medium's
                        coefficients are applied by the library per CONF_MEDIUM_TYPE).
    Other medium + propane preset → not permitted; propane ranges are propane-specific.

    Top-mount (TD40/TD200/Pro-200B) + Custom → standard range (0..height), where `height`
                        is the "Max Water Level Height" (the fill-percentage
                        scale, same meaning as for bottom-mount sensors).
    Top-mount + IBC preset → standard range (0..preset_height) with the same
                        meaning.

    For both top-mount cases, `sensor_mount_height` (the fourth tuple element)
    carries CONF_TOP_MOUNT_SENSOR_HEIGHT — the Mopeka app's "Overall Height":
    the sensor's physical mounting height above the tank bottom. This may be
    greater than the max water level height when the sensor sits above the
    true max-fill line (headspace), in which case raw air-gap readings never
    reach 0 even at 100% full. sensor.py uses this (not the max water level
    height) to convert raw air-gap into fluid height, then still uses the max
    water level height as the percentage scale. When unset (0, the default),
    it falls back to the max water level height, reproducing the pre-existing
    zero-headspace assumption for backward compatibility. Always None for
    non-top-mount ranges, where it is not applicable.

    Legacy entries without CONF_MEDIUM_TYPE default to propane.
    """
    tank_size = normalize_tank_size(entry_data.get(CONF_TANK_SIZE))
    if tank_size is None:
        return None
    medium_type = entry_data.get(CONF_MEDIUM_TYPE, DEFAULT_MEDIUM_TYPE)
    if tank_size == TankSize.CUSTOM:
        height = entry_data.get(CONF_CUSTOM_TANK_HEIGHT, DEFAULT_CUSTOM_TANK_HEIGHT)
        if height <= 0:
            return None
        if entry_data.get(CONF_TOP_MOUNT, False):
            return (
                0.0,
                float(height),
                False,
                _resolve_sensor_mount_height(entry_data, float(height)),
            )
        return (0.0, float(height), False, None)
    # IBC tote presets are valid for any non-propane medium (bottom-mount and
    # top-mount sensors).
    ibc_range = IBC_TANK_SIZE_RANGES.get(tank_size)
    if ibc_range is not None:
        empty_mm, full_mm = ibc_range
        if entry_data.get(CONF_TOP_MOUNT, False):
            return (
                0.0,
                full_mm,
                False,
                _resolve_sensor_mount_height(entry_data, full_mm),
            )
        return (empty_mm, full_mm, False, None)
    # Propane presets are calibrated for propane coefficients only.
    if medium_type != DEFAULT_MEDIUM_TYPE:
        return None
    tank_range = TANK_SIZE_RANGES.get(tank_size)
    if tank_range is None:
        return None
    return (*tank_range, tank_size in HORIZONTAL_TANK_SIZES, None)


def _resolve_sensor_mount_height(
    entry_data: Mapping[str, Any], max_water_level_height: float
) -> float:
    """Return the top-mount sensor's mounting height above the tank bottom.

    Falls back to the max water level height (i.e. assumes the sensor sits
    exactly at the max-fill line, with no headspace) when unset, reproducing
    behavior from before CONF_TOP_MOUNT_SENSOR_HEIGHT existed.
    """
    sensor_mount_height = entry_data.get(
        CONF_TOP_MOUNT_SENSOR_HEIGHT, DEFAULT_TOP_MOUNT_SENSOR_HEIGHT
    )
    if sensor_mount_height <= 0:
        return max_water_level_height
    return float(sensor_mount_height)


def _get_tank_capacity(entry_data: Mapping[str, Any]) -> tuple[float, str] | None:
    """Return total tank capacity value and unit, or None if unavailable.

    For preset tanks the capacity is looked up from TANK_SIZE_CAPACITIES
    (gallons); kilogram- and liter-rated presets report their label units.
    For custom tanks the user-supplied CONF_TANK_CAPACITY is used (0 = disabled).
    Propane custom entries may use kilograms; all custom entries may use gallons.
    Non-propane custom entries may use liters.
    """
    tank_size = normalize_tank_size(entry_data.get(CONF_TANK_SIZE))
    if tank_size is None:
        return None
    if tank_size == TankSize.CUSTOM:
        capacity = float(entry_data.get(CONF_TANK_CAPACITY, DEFAULT_TANK_CAPACITY))
        if capacity <= 0:
            return None
        capacity_unit = entry_data.get(
            CONF_TANK_CAPACITY_UNIT, DEFAULT_TANK_CAPACITY_UNIT
        )
        medium_type = entry_data.get(CONF_MEDIUM_TYPE, DEFAULT_MEDIUM_TYPE)
        if (
            medium_type == DEFAULT_MEDIUM_TYPE
            and capacity_unit == CAPACITY_UNIT_KILOGRAMS
        ):
            return (capacity, CAPACITY_UNIT_KILOGRAMS)
        if medium_type != DEFAULT_MEDIUM_TYPE and capacity_unit == CAPACITY_UNIT_LITERS:
            return (capacity, CAPACITY_UNIT_LITERS)
        return (capacity, CAPACITY_UNIT_GALLONS)
    rated_kg = TANK_SIZE_RATED_KG.get(tank_size)
    if rated_kg is not None:
        # Kilogram-rated cylinders (Euro/ZA/NZ) report mass, not gallons.
        return (rated_kg, CAPACITY_UNIT_KILOGRAMS)
    rated_liters = TANK_SIZE_RATED_LITERS.get(tank_size)
    if rated_liters is not None:
        return (rated_liters, CAPACITY_UNIT_LITERS)
    preset_capacity = TANK_SIZE_CAPACITIES.get(tank_size)
    return (
        (preset_capacity, CAPACITY_UNIT_GALLONS)
        if preset_capacity is not None
        else None
    )


def make_sensor_update_to_bluetooth_data_update(
    tank_range: tuple[float, float, bool, float | None] | None,
    top_mount: bool,
    medium_type: str | None,
    propane_preset: str | None,
    tank_capacity: tuple[float, str] | None = None,
    propane_mix: float = DEFAULT_PROPANE_MIX,
) -> Callable[[SensorUpdate], PassiveBluetoothDataUpdate]:
    """Return a sensor update converter that optionally synthesizes a tank fill %."""
    # Latch state: True when the last known quality was ≤ _QUALITY_EMPTY_LATCH_THRESHOLD.
    # Held across updates so that a momentarily-bounced level reading after the
    # tank drains empty does not appear as a non-zero fill percentage.
    empty_latched = False

    def sensor_update_to_bluetooth_data_update(
        sensor_update: SensorUpdate,
    ) -> PassiveBluetoothDataUpdate:
        """Convert a sensor update to a bluetooth data update."""
        nonlocal empty_latched
        entity_descriptions: dict[PassiveBluetoothEntityKey, EntityDescription] = {
            device_key_to_bluetooth_entity_key(device_key): SENSOR_DESCRIPTIONS[
                device_key.key
            ]
            for device_key in sensor_update.entity_descriptions
            if device_key.key in SENSOR_DESCRIPTIONS
        }
        entity_data: dict[PassiveBluetoothEntityKey, str | float | int | None] = {
            # SensorValue.native_value is typed broader (also date/datetime/Decimal)
            # than any value mopeka_iot_ble actually produces for this integration.
            device_key_to_bluetooth_entity_key(device_key): sensor_values.native_value  # type: ignore[misc]
            for device_key, sensor_values in sensor_update.entity_values.items()
        }
        # mopeka_iot_ble converts echo time to mm assuming pure propane.  Sound
        # travels faster in a butane blend, so rescale the level before use.
        if propane_mix != DEFAULT_PROPANE_MIX:
            temp_c = next(
                (
                    value.native_value
                    for key, value in sensor_update.entity_values.items()
                    if key.key == "temperature"
                    and isinstance(value.native_value, (int, float))
                ),
                _REFERENCE_TEMPERATURE_C,
            )
            level_scale = _propane_mix_level_scale(temp_c, propane_mix)
            for entity_key, value in entity_data.items():
                if entity_key.key == "tank_level" and isinstance(value, (int, float)):
                    entity_data[entity_key] = round(value * level_scale)
        # mopeka_iot_ble always supplies a non-None SensorValue.name (either an
        # explicit string or an auto-generated Title Case fallback derived from
        # the key), which would otherwise hard-set Entity._attr_name and take
        # priority over translation_key. Suppress it to None for every key we
        # have our own SENSOR_DESCRIPTIONS translation_key for, so our own
        # (sentence case, localizable) strings.json name applies instead.
        entity_names: dict[PassiveBluetoothEntityKey, str | None] = {
            device_key_to_bluetooth_entity_key(device_key): (
                None if device_key.key in SENSOR_DESCRIPTIONS else sensor_values.name
            )
            for device_key, sensor_values in sensor_update.entity_values.items()
        }

        # Update empty-tank latch state from the current reading_quality value.
        # Quality ≤ _QUALITY_EMPTY_LATCH_THRESHOLD (0–1 stars) indicates the sensor
        # is likely picking up acoustic reflections inside an empty tank rather than
        # a real liquid surface.  The latch holds at zero until quality recovers so
        # that brief bounces above the threshold do not cause a false non-zero level.
        for device_key, sensor_values in sensor_update.entity_values.items():
            if device_key.key == "reading_quality":
                quality = sensor_values.native_value
                if isinstance(quality, (int, float)):
                    new_latched = quality <= _QUALITY_EMPTY_LATCH_THRESHOLD
                    if new_latched != empty_latched:
                        _LOGGER.debug(
                            "Empty-tank latch %s (reading_quality=%s)",
                            "engaged" if new_latched else "released",
                            quality,
                        )
                    empty_latched = new_latched
                break

        # Synthesize a tank fill percentage sensor when a calibrated range is known.
        # Vertical tanks: linear interpolation between empty and full mm.
        # Horizontal tanks: cylindrical cross-section geometry for accurate
        #   volume-based fill percentage.
        if tank_range is not None:
            empty_mm, full_mm, is_horizontal, sensor_mount_height = tank_range
            for device_key in sensor_update.entity_values:
                if device_key.key == "tank_level":
                    tank_level_entity_key = device_key_to_bluetooth_entity_key(
                        device_key
                    )
                    pct_entity_key = PassiveBluetoothEntityKey(
                        _TANK_LEVEL_PERCENT_KEY, device_key.device_id
                    )
                    entity_descriptions[pct_entity_key] = SENSOR_DESCRIPTIONS[
                        _TANK_LEVEL_PERCENT_KEY
                    ]
                    entity_names[pct_entity_key] = None
                    raw_level = entity_data[tank_level_entity_key]
                    fill_pct: float | None = None
                    if isinstance(raw_level, (int, float)):
                        level_for_calc = float(raw_level)
                        if top_mount:
                            # Top-mount sensors report air gap from the sensor
                            # (mounted at sensor_mount_height above the tank
                            # bottom, which may sit above the max-fill line) to
                            # the fluid surface; convert to fluid height first,
                            # then clamp to the sensor's own physical mount
                            # height (fluid can't be higher than the sensor).
                            mount_height = (
                                sensor_mount_height
                                if sensor_mount_height is not None
                                else full_mm
                            )
                            level_for_calc = mount_height - level_for_calc
                            level_for_calc = min(mount_height, max(0.0, level_for_calc))
                        else:
                            level_for_calc = min(full_mm, max(0.0, level_for_calc))
                        # Report tank_level as fluid height for top-mount sensors.
                        if top_mount:
                            entity_data[tank_level_entity_key] = level_for_calc
                        if is_horizontal:
                            # Cylindrical geometry: volume fraction is
                            # non-linear with respect to fluid height.
                            frac_empty = _circular_segment_fraction(empty_mm, full_mm)
                            frac_reading = _circular_segment_fraction(
                                level_for_calc, full_mm
                            )
                            pct = (
                                (frac_reading - frac_empty) / (1.0 - frac_empty) * 100.0
                            )
                        else:
                            # Vertical / custom: linear interpolation.
                            pct = (
                                (level_for_calc - empty_mm)
                                / (full_mm - empty_mm)
                                * 100.0
                            )
                        fill_pct = round(min(100.0, max(0.0, pct)), 1)
                    # Empty-tank latch: when quality is 0–1 stars the sensor is likely
                    # detecting acoustic reflections inside the empty tank.  Override
                    # the calculated fill percentage to 0 and report the raw level as
                    # empty_mm so that all derived sensors (volume, percentage) agree.
                    if empty_latched:
                        fill_pct = 0.0
                        entity_data[tank_level_entity_key] = empty_mm
                    entity_data[pct_entity_key] = fill_pct

                    # Synthesize a tank volume sensor when total capacity is known.
                    if tank_capacity is not None:
                        capacity_value, capacity_unit = tank_capacity
                        vol_entity_key = PassiveBluetoothEntityKey(
                            _TANK_VOLUME_KEY, device_key.device_id
                        )
                        if capacity_unit == CAPACITY_UNIT_KILOGRAMS:
                            entity_descriptions[vol_entity_key] = replace(
                                SENSOR_DESCRIPTIONS[_TANK_VOLUME_KEY],
                                native_unit_of_measurement=UnitOfMass.KILOGRAMS,
                            )
                            entity_names[vol_entity_key] = None
                        elif capacity_unit == CAPACITY_UNIT_LITERS:
                            entity_descriptions[vol_entity_key] = replace(
                                SENSOR_DESCRIPTIONS[_TANK_VOLUME_KEY],
                                native_unit_of_measurement=UnitOfVolume.LITERS,
                            )
                            entity_names[vol_entity_key] = None
                        else:
                            entity_descriptions[vol_entity_key] = SENSOR_DESCRIPTIONS[
                                _TANK_VOLUME_KEY
                            ]
                            entity_names[vol_entity_key] = None
                        entity_data[vol_entity_key] = (
                            round(fill_pct / 100.0 * capacity_value, 2)
                            if fill_pct is not None
                            else None
                        )

        # Inject a diagnostic sensor that reflects the configured medium type.
        if medium_type is not None:
            for device_id in sensor_update.devices:
                med_key = PassiveBluetoothEntityKey(_MEDIUM_TYPE_KEY, device_id)
                entity_descriptions[med_key] = SENSOR_DESCRIPTIONS[_MEDIUM_TYPE_KEY]
                entity_data[med_key] = medium_type
                entity_names[med_key] = None

        # Inject a diagnostic sensor that reflects the configured tank preset.
        if propane_preset is not None:
            for device_id in sensor_update.devices:
                preset_key = PassiveBluetoothEntityKey(_PROPANE_PRESET_KEY, device_id)
                entity_descriptions[preset_key] = SENSOR_DESCRIPTIONS[
                    _PROPANE_PRESET_KEY
                ]
                entity_data[preset_key] = propane_preset
                entity_names[preset_key] = None

        return PassiveBluetoothDataUpdate(
            devices={
                device_id: sensor_device_info_to_hass_device_info(device_info)
                for device_id, device_info in sensor_update.devices.items()
            },
            entity_descriptions=entity_descriptions,
            entity_data=entity_data,
            entity_names=entity_names,
        )

    return sensor_update_to_bluetooth_data_update


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MopekaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Mopeka BLE sensors."""
    _LOGGER.debug("Setting up Mopeka sensors for entry %s", entry.entry_id)
    coordinator = entry.runtime_data
    tank_range = _get_tank_level_range(entry.data)
    top_mount = entry.data.get(CONF_TOP_MOUNT, False)
    medium_type = entry.data.get(CONF_MEDIUM_TYPE)
    propane_preset = normalize_tank_size(entry.data.get(CONF_TANK_SIZE))
    tank_capacity = _get_tank_capacity(entry.data)
    processor = PassiveBluetoothDataProcessor(
        make_sensor_update_to_bluetooth_data_update(
            tank_range,
            top_mount,
            medium_type,
            propane_preset,
            tank_capacity,
            _get_propane_mix(entry.data),
        )
    )
    entry.async_on_unload(
        processor.async_add_entities_listener(
            MopekaBluetoothSensorEntity, async_add_entities
        )
    )
    entry.async_on_unload(coordinator.async_register_processor(processor))


class MopekaBluetoothSensorEntity(
    PassiveBluetoothProcessorEntity[
        PassiveBluetoothDataProcessor[str | float | int | None, SensorUpdate]
    ],
    SensorEntity,
):
    """Representation of a Mopeka sensor."""

    @property
    def native_value(self) -> str | int | float | None:
        """Return the native value."""
        return self.processor.entity_data.get(self.entity_key)

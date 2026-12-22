# Changelog

All notable changes to this project will be documented in this file.

## [2026.12.21.1] - 2026-12-21

### 🚨 Action Required

- **South Africa, New Zealand, and Israel presets:** level, fill, and volume readings rise after upgrading (about 9% at 20 °C for 60% propane, 4% for 80%), so check any automation thresholds. No reconfiguration is needed; set **Propane mix** to 100 to keep the old readings. Other presets are unaffected.

### 🎉 New Features!

- Added a **Propane mix** setting for bottom-mount propane tanks that corrects the level for propane/butane blends, using the Mopeka app's formula. Leave it empty for the regional default: 60% for South Africa and New Zealand, 80% for Israel, 100% elsewhere.
- Added New Zealand 3.7 kg and 8.5 kg presets from Tank Check 2.9.29.

### 🛠️Changed

- Bumped integration version to `2026.12.21.1`.

### ✅ Tests

- Added unit and options-flow tests for the propane mix setting.

### ⚙️ CI

- Updated the test harness to Home Assistant 2026.12.2, plus `ruff`, `mypy`, hassfest, and the GitHub Actions versions.

### 📚 Docs

- README explains how to uninstall and hand devices back to core Mopeka.
- `agent.md` requires config entries to stay loadable by core (entry `VERSION` never above core's).

## [2026.12.20.1] - 2026-12-20

### 🚨 Action Required

- **Home Assistant 2026.11 or earlier:** upgrade to 2026.12.0 or newer to install this release; users already on 2026.12.0 or newer are unaffected.

### 🛠️Changed

- Required `mopeka-iot-ble>=1.0.0`, a floor at the version core 2026.12.0 pins; hassfest rejects an exact pin of a package core ships.
- Removed the Pro-200B compatibility shim; `mopeka-iot-ble` 1.0.0 supports device type `0x12` natively.
- Raised the minimum Home Assistant version to 2026.12.0.
- Switched to calendar versions (`YYYY.MM.DD.N`).
- Added `categories` and `connectivity` to the manifest, matching core.
- Bumped integration version to `2026.12.20.1`.

### ✅ Tests

- Moved to the `pytest-homeassistant` 2026.12.0 harness with exact dev pins.
- Turned the Pro-200B shim test into a regression test against `mopeka-iot-ble` 1.0.0.

### ⚙️ CI

- CI asserts the installed core, harness, and library versions, and that the manifest floor equals core's pin.
- Added Dependabot, ignoring `mopeka-iot-ble`.

### 📚 Docs

- README explains the calendar versions and the `mopeka-iot-ble` requirement.
- Ideas adapted from [trooperthorn/ha_int_mopeka](https://github.com/trooperthorn/ha_int_mopeka).

## [0.4.4] - 2026-11-15

### 🚨 Action Required

- **Home Assistant 2026.9 or earlier:** upgrade to 2026.10 or newer to install and configure this release; users already on 2026.10 or newer are unaffected.

### 🎉 New Features!

- Manual top-mount selection can now be turned off in reconfigure or options; automatically detected top-mount models remain locked to AIR.

### 🛠️Changed

- Bumped integration version to `0.4.4`.

### ✅ Tests

- Added real Home Assistant flow tests for single reloads and regression tests for reversible top-mount settings.

### 📚 Docs

- Updated Marketplace and HACS installation instructions, minimum Home Assistant version, feature guidance, and screenshots.

### 🐛 Fixed

- Prevented duplicate config entry reloads when saving reconfigure or options flows.

## [0.4.3] - 2026-11-15

### 🎉 New Features!

- Added 113 regional propane/LPG tank presets across Latin America, Israel, South Korea, the Philippines, and Bangladesh; liter-rated presets report remaining volume in liters (#30).
- Excluded Colombia's horizontal 500 gal tank because the source lists an implausible 9000 mm diameter.

### 🛠️Changed

- Bumped integration version to `0.4.3`.

### 📚 Docs

- Added `agent.md` with project guidance for contributors.

## [0.4.2] - 2026-11-08

### 🐛 Fixed

- Fixes a previous bug ([#9](https://github.com/bb12489/mopeka-enhanced/issues/9)): kilogram-rated propane presets (Euro, South African and New Zealand) now report the tank volume sensor in **kilograms** (rated weight × fill percentage) instead of gallons. Previously only the Custom tank type could use kilograms, so changing from a gallon/pound preset to a kg preset kept the sensor in gallons. Pound-rated presets, including Flame King, still report gallons.

### ⚠️ Notes

- **Statistics warning:** when the tank volume sensor changes unit (for example after reconfiguring from a gallon preset to a kg preset), Home Assistant will show a long-term statistics warning ("units changed") for that sensor. This is expected. Review it under Developer tools → Statistics, where you can fix or clear the old statistics.

## [0.4.1] - 2026-11-07

### ✨ Added

- Flame King 5 lb (YSN5LB) and 10 lb (YSN10LB) vertical propane cylinder presets, popular with overlanders. These cylinders are not in the official Mopeka app's tank list, so the full-level heights (155 mm and 253 mm) are estimated from the cylinders' published dimensions and rated propane capacity (the same method reproduces the app's 20 lb and 40 lb heights within ~3%). Expect up to roughly ±10% until confirmed with a measured full-tank reading; use a custom tank if you need exact calibration.

## [0.4.0] - 2026-10-16

### ✨ Added

- New Zealand (`nz`) propane tank presets (4.5 kg, 6 kg, 9 kg, 11 kg, 14 kg, 18 kg), sourced from the official Mopeka app's combined Australia/NZ tank geometry data ([#24](https://github.com/bb12489/mopeka-enhanced/issues/24)). NZ LPG is a 60/40 propane/butane blend like South Africa's, so these use propane acoustic coefficients and will be slightly approximate.
- A manual "sensor is mounted at the top of the tank" override, available during initial setup and reconfigure ([#22](https://github.com/bb12489/mopeka-enhanced/issues/22)). TD40/TD200/Pro-200B are still auto-detected as top-mount automatically and can't be switched off, but any other model — e.g. a Pro Check clipped inside a tank lid instead of through-wall bottom-mounted — can now opt into the same air-gap fill math by checking this box, rather than reporting an empty tank as 100% full.

## [0.3.0] - 2026-08-03

### 🚨 Action Required

- If you added a Pro-200B sensor between the `0.2.9` and `0.3.0` releases, remove and re-add it (Settings → Devices & Services → Mopeka → Delete, then re-discover) so it's classified as top-mount on setup. Top-mount status is only determined at initial discovery, not on reconfigure.

### 🐛 Fixed

- Pro-200B sensors are now correctly classified as top-mount (air-gap) devices, matching TD40/TD200 handling. `0.2.9` fixed discovery (the device would appear and get sensors), but left it classified as bottom-mount, so `tank_level`/fill % used the raw air-gap reading directly instead of converting it to fluid height — producing inaccurate readings. `_is_top_mount_sensor()` also previously masked the manufacturer-data model byte to its lower nibble (`& 0x0F`), which can never match Pro-200B's `0x12`; it now compares the full byte.

## [0.2.9] - 2026-08-03

### 🐛 Fixed

- Mopeka Pro-200B sensors now get discovered correctly. The pinned `mopeka-iot-ble==0.8.0` library predates upstream's Pro-200B support ([Bluetooth-Devices/mopeka-iot-ble#71](https://github.com/Bluetooth-Devices/mopeka-iot-ble/pull/71)), so `supported()` returned `False` and Home Assistant aborted bluetooth discovery with "not_supported" even though our own `manifest.json` already listed the device's manufacturer-data signature. Added a temporary local compatibility shim (`_mopeka_iot_ble_compat.py`) that patches the library's device table in place to match upstream's fix; it will be removed once `mopeka-iot-ble` publishes a release that includes it natively.

## [0.2.8] - 2026-07-25

### 🚨 Action Required

- Existing **top-mount (TD40/TD200)** sensors must be **reconfigured** (Settings → Devices & Services → Mopeka → Reconfigure, or the entry's Options) to pick up the headspace fix below — the new "Sensor mount height" field defaults to 0 (old zero-headspace behavior) until you explicitly set it. No action needed for bottom-mount sensors or if your top-mount sensor has no headspace.

### 🐛 Fixed

- Top-mount (TD40/TD200) sensors now correctly support a sensor mount height that differs from the max water level height, matching the two-value model the official Mopeka app uses ("Max Water Level Height" and "Overall Height"). Previously, any headspace caused the tank to never reach 100% full.

### 🎉 New Features!

- Added a "Sensor mount height" field for top-mount sensors, available in initial setup, reconfigure, and the options flow.

### 🛠️Changed

- Renamed the "Tank volume" sensor to "Tank volume remaining" for clarity.
- Standardized several sensor names to sentence case for consistency (`Battery Voltage` → `Battery voltage`, `Tank Level` → `Tank level`, `Signal Strength` → `Signal strength`).
- Bumped integration version to `0.2.8`.

## [0.2.7] - 2026-07-25

### 🛠️Changed

- Removed the "Tank level (kilograms)" / "Tank level (liters)" custom sensor name overrides so the volume sensor falls back to its default entity name.
- Added debug logging throughout integration setup/unload/reload, config flow discovery, and the empty-tank quality latch transitions to aid troubleshooting.
- Bumped integration version to `0.2.7`.

### ✅ Tests

- Added real end-to-end integration tests (`tests_integration/`) against a live Home Assistant instance, alongside the existing stub-based unit tests.

### ⚙️ CI

- Skip the `quality` job on scheduled runs.
- Added `mypy` static type checking to CI.

### 📚 Docs

- Added a "Code quality" section to the README.

## [0.2.6] - 2026-06-20

### 🎉 New Features!

- Added South Africa (`za`) propane tank presets
- Added German (`de`) translations for the integration UI — thanks to [@BreitiDE](https://github.com/BreitiDE) for the contribution! (#12)
- Added support for Mopeka Pro 200B sensor discovery
- Added an empty-tank quality latch to suppress false readings from reflection bounces at near-empty levels

### 🛠️Changed

- Renamed the tank volume sensor display label to `Tank volume`
- Bumped integration version to `0.2.6`

## [0.2.5] - 2026-04-10

### Changed

- Promoted `0.2.5-Beta1` to stable `0.2.5` with no additional code changes.
- Bumped integration version in `custom_components/mopeka/manifest.json` to `0.2.5`.

## [0.2.5-Beta1] - 2026-04-10

### Changed

- Replaced legacy horizontal ASME presets with a manufacturer-specific ASME under-mount catalog (Flame King, Manchester, Armebe, and Generic/Legacy), including new preset keys, capacities, and tank ID-based height ranges.
- Reordered the ASME portion of the propane preset dropdown to be grouped by manufacturer while leaving non-ASME presets unchanged.
- Updated preset translations and selector labels in both `strings.json` and `translations/en.json` for the new ASME catalog.
- Added compatibility aliases so previously stored ASME preset keys continue to resolve to current presets.
- Bumped integration version in `custom_components/mopeka/manifest.json` to `0.2.5-Beta1`.

### Added

- Added local developer dependency management via `requirements-dev.txt`.
- Added `.venv/`, `venv/`, and `.python-version` to `.gitignore`.
- Added README development guidance for local test/lint/format commands and links to workflow-based HACS/Hassfest validation.

## [0.2.4] - 2026-04-07

### Changed

- Removed unit labels from the tank capacity number input field in custom tank configuration forms. The unit is now selected exclusively via the separate capacity unit dropdown menu, eliminating UI redundancy and confusion.
- Simplified config flow by eliminating redundant `_CUSTOM_CAPACITY_KG_SELECTOR` and `_CUSTOM_CAPACITY_L_SELECTOR` constants; all capacity inputs now use a single unitless selector.
- Bumped integration version in `custom_components/mopeka/manifest.json` to `0.2.4`.

### Added

- Added parameterized regression test `test_dropdown_unit_and_capacity_drive_tank_volume_output` to verify that the selected capacity unit dropdown plus entered capacity value correctly drive the synthesized tank volume sensor's unit and numeric output across all three unit paths (gallons, kilograms, liters).

## [0.2.3] - 2026-04-07

### Changed

- Consolidated recent tank/key naming updates in the release notes: normalized tank preset keys to canonical orientation suffixes (`_v` / `_h`) and standardized horizontal ASME naming (`*_asme_h`) while preserving legacy alias compatibility for existing configs.
- Hardened config-flow naming/default handling so persisted preset keys are normalized and selector defaults remain valid after naming updates.

### Added

- Added CI quality coverage in `.github/workflows/validate.yml` for `pytest`, `ruff check`, and `ruff format --check`.
- Added the `tests/` directory to version control and updated `.gitignore` accordingly so CI can execute the full suite.

### Fixed

- Fixed GitHub Actions `pytest` failures caused by a non-subscriptable test stub type in `tests/conftest.py` (`_PassiveBluetoothDataProcessor`) under CI Python typing paths.
- Bumped integration version in `custom_components/mopeka/manifest.json` to `0.2.3`.

## [0.2.2] - 2026-04-07

### Added

- Added a `quality` GitHub Actions job in `.github/workflows/validate.yml` to run the same required local checks in CI: `pytest`, `ruff check`, and `ruff format --check`.

### Changed

- Added the `tests/` directory to version control so automated checks can run against the full test suite in GitHub Actions.
- Updated `.gitignore` to stop ignoring `tests/`.
- Bumped integration version in `custom_components/mopeka/manifest.json` to `0.2.2`.

## [0.2.1] - 2026-04-07

### Fixed

- Corrected `manifest.json` version, which still reported `0.1.9` at the time the `0.2.0` release was published, causing a version mismatch between what Home Assistant displayed and what HACS reported.

## [0.2.0] - 2026-04-06

### Added

- Added new propane tank presets sourced directly from the official Mopeka app `tank_types.js` file: 120 gal vertical, 150 gal horizontal, 250 gal horizontal, 12 kg, 18 kg, and 48 kg.

### Changed

- Updated existing tank presets to match the official Mopeka app `tank_types.js` data, including the horizontal 120 gal preset mapping and the 1000 gal horizontal tank height.
- Updated the related preset labels and translations to match the revised and newly added tank options.

## [0.1.9] - 2026-04-05

### Fixed

- Fixed capacity unit dropdown not updating the number input field unit label in custom tank configuration forms. Changing the unit now refreshes the form so the input field label reflects the selected unit (gallons, kilograms, or liters) before saving.

## [0.1.8] - 2026-04-05

### Added

- Added custom tank capacity unit selection for propane custom tanks: `gallons` or `kilograms`.
- Added custom tank capacity unit selection for non-propane custom tanks: `gallons` or `liters`.

### Changed

- Updated custom tank configuration forms to display capacity input fields with the correct unit based on the selected capacity unit.
- Updated synthesized tank level capacity sensor behavior so custom tanks report in the selected unit (`gallons`, `kilograms`, or `liters`).
- Updated related UI text and translations for consistent capacity unit labeling.

## [0.1.7] - 2026-04-05

### Fixed

- Corrected top-down (TD40/TD200) tank math to explicitly convert air-gap readings into fluid height before calculating tank fill percentage and volume.
- Updated top-down custom and IBC range handling to use a standard `0..depth` calibration range, with conversion applied as `fluid_height = depth - air_gap`.
- Top-down `tank_level` now reports fluid height after conversion, matching bottom-mount semantics.

### Changed

- Updated inline documentation/comments to reflect explicit top-down air-gap conversion behavior.

## [0.1.6] - 2026-04-05

### Changed

- Simplified IBC tote preset names by removing inch/centimeter dimensions from display labels.
- Updated horizontal ASME propane preset labels to remove legacy under-mount wording and display as "Horizontal ASME".

## [0.1.5] - 2026-04-05

### Added

- **Euro propane tank presets** — three new presets for European-style LPG cylinders are now available in the propane tank configuration selector:
  - 6 kg (Euro) — fill height range 38.1 mm – 336.0 mm
  - 11 kg (Euro) — fill height range 38.1 mm – 366.0 mm
  - 14 kg (Euro) — fill height range 38.1 mm – 467.0 mm
- Heights sourced from the Mopeka ESPHome component. Usable volume (gallons) is derived at propane density ≈ 1.921 kg/gal.
- The "Tank preset" diagnostic sensor correctly labels the Euro presets.
- The "Tank fill" percentage sensor works for Euro presets with no additional configuration.

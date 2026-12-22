# Mopeka Enhanced

> **Development Status:** This integration is under active, heavy development. Code changes and updates are frequent. Please review the latest release notes to check for important changes or migration guidance.

[![Marketplace / HACS](https://img.shields.io/badge/Marketplace%20%2F%20HACS-Custom-orange.svg?style=for-the-badge)](https://www.home-assistant.io/integrations/marketplace/) [![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.12.0%2B-41BDF5.svg?style=for-the-badge)](https://www.home-assistant.io/) [![Active Installations](https://raw.githubusercontent.com/golles/ha-active-installation-badges/main/badges/mopeka.svg)](https://github.com/golles/ha-active-installation-badges) [![Quality Scale](https://img.shields.io/badge/Quality%20Scale-Custom-795548.svg?style=for-the-badge)](https://www.home-assistant.io/docs/quality_scale/) [![HACS Validate](https://img.shields.io/github/actions/workflow/status/bb12489/mopeka-enhanced/validate.yml?branch=main&style=for-the-badge&label=HACS+Validate)](https://github.com/bb12489/mopeka-enhanced/actions/workflows/validate.yml) [![Hassfest](https://img.shields.io/github/actions/workflow/status/bb12489/mopeka-enhanced/hassfest.yml?branch=main&style=for-the-badge&label=Hassfest)](https://github.com/bb12489/mopeka-enhanced/actions/workflows/hassfest.yml) [![GitHub Release](https://img.shields.io/github/v/release/bb12489/mopeka-enhanced.svg?style=for-the-badge)](https://github.com/bb12489/mopeka-enhanced/releases) [![License](https://img.shields.io/github/license/bb12489/mopeka-enhanced?style=for-the-badge)](LICENSE) [![Donate](https://img.shields.io/badge/Donate-PayPal-blue.svg?style=for-the-badge)](https://www.paypal.com/paypalme/BryantBeers)

## Intro

This is an enhanced version of Home Assistant's native Mopeka integration by `@bdraco`. It uses the same `mopeka_iot_ble` library to talk to the sensors — no changes there.

The native integration gives you a raw fluid-level reading, leaving you to build template sensors for fill percentage or remaining volume. Mopeka Enhanced adds tank presets, a guided setup flow, and ready-to-use fill and remaining-volume sensors — no templating required.

Mopeka Enhanced overrides the native HA integration while keeping your existing Mopeka devices intact. You'll need to reconfigure them once to pick up the new tank presets and sensors.

## AI Disclaimer

Yes, this was vibecoded. I'm not a developer — I'm an IT Systems Engineer with a solid grasp of what's going on. The enhancements were built with GitHub Copilot (Claude Opus/Sonnet) in the HA dev container; research and real-world verification were done by me.

The project's HA/HACS checks and tests pass. I've compared real-world readings on a 40 lb vertical propane tank, a 100 lb horizontal propane tank, and a 330 gal IBC tote (fresh water) with the Mopeka app. Horizontal preset readings can differ because this integration uses a different fill calculation.

Contributions welcome — bug fixes, efficiency improvements, docs, or additional tank presets. Maybe one day this makes it back upstream into HA core!

## Features

- 🛢️ **Propane/LPG tank presets** — vertical and horizontal tanks across North America, Europe, South Africa, New Zealand, Latin America, Israel, South Korea, the Philippines, and Bangladesh. Version 0.4.3 added 113 regional presets; Flame King and ASME tanks are also included.
- 🚰 **IBC tote presets** — 275 gal and 330 gal for non-propane media, including water and diesel.
- 📏 **Custom tanks** — enter usable fill height in millimeters and capacity. Custom propane tanks support gallons or kilograms; other media support gallons or liters.
- 📡 **Top-mount support** — TD40, TD200, and Pro-200B are detected automatically. Other sensors can use a manual top-mount override when they measure the air gap above the liquid. A separate sensor mount height accounts for headspace above the full-tank level.
- 🧭 **Guided setup** — Bluetooth discovery and manual device selection, plus reconfigure and options flows that adapt to the medium and sensor mounting position.
- 🧮 **Horizontal preset calculations** — circular-segment math converts liquid height into fill percentage for horizontal cylindrical presets.
- 📊 **Tank sensors** — raw level, fill percentage, and remaining volume in gallons, kilograms, or liters according to the selected preset or custom capacity.
- 🔎 **Diagnostics and empty-tank handling** — medium and preset labels, battery, reading quality, and other device diagnostics; low reading quality near empty latches the calculated fill at 0% until readings recover.

## A Word on Tank Presets

Non-ASME regional tank dimensions come from the `tank_types.js` file extracted from the Mopeka tank app: [mopeka-tank-types](https://github.com/bb12489/mopeka-tank-types). Some regions share tank geometry and use an existing matching preset. The Colombian horizontal 500 gal entry is excluded because its source diameter of 9000 mm needs verification.

ASME horizontal tank presets are sourced directly from manufacturer spec sheets — see the source list on the [wiki](https://github.com/bb12489/mopeka-enhanced/wiki#supported-horizontal-propane-tanks--sources).

## Screenshots

### Setup and mounting position

<img src="images/screenshots/setup_medium.png" alt="Medium type and manual top-mount option" width="75%" />

### Propane presets

<img src="images/screenshots/propane_presets_current.png" alt="Propane tank preset selector" width="75%" />

### Sensors

<img src="images/screenshots/sensors_current.png" alt="Tank fill, remaining volume, and diagnostic sensors" width="75%" />

## Horizontal Tank Geometry

For a horizontal cylinder, the same change in liquid height represents different amounts of liquid near the bottom and near the middle. Horizontal **presets** use a circular-segment calculation to account for that changing cross-section.

The calculation uses the preset tank's diameter and a fixed empty-reading offset, then applies its rated capacity to report the amount remaining. It models a cylindrical cross-section; it does not separately model rounded endcaps. Custom tanks currently use a **linear** height-to-fill calculation, even when the entered height is a horizontal tank's diameter. See `custom_components/mopeka/sensor.py` for the implementation.

## Propane Mix

Sound travels faster through butane than propane, so a propane/butane blend reads low if it is treated as pure propane. The **Propane mix** field on the propane tank step sets the percentage of propane in your LPG, and the level is corrected for it at the measured temperature.

Leave it empty to use the regional default for the selected preset: 60% for South Africa and New Zealand, 80% for Israel, and 100% for everything else, including custom tanks. If your supplier states a different blend, enter it. Clear the field to return to the default.

## Top-Mount Sensors (TD40/TD200/Pro-200B)

Top-mount sensors measure the **air gap** from the sensor down to the liquid surface, rather than liquid height from the tank bottom. TD40, TD200, and Pro-200B devices are detected automatically and stay locked to AIR. For other sensors mounted at the top, enable the manual top-mount option during setup, reconfigure, or the options flow. You can turn that manual option off later through reconfigure or options.

Two heights determine the calculated fill:

- **Max Water Level Height** — the fill height at 100% full, measured from the tank bottom. Enter it for a custom tank; an IBC preset supplies it automatically.
- **Sensor mount height** (Mopeka app's "Overall Height") — the height of the sensor's own mounting point above the tank bottom. Leave at 0 if the sensor sits flush with the max-fill line (the default, matching older versions of this integration). If your sensor sits above the max-fill line (headspace, a vent, a raised fitting), set the true mounting height here so the tank can reach 100% instead of maxing out early.

For a custom tank, both heights can be set during initial setup, reconfigure, or the options flow. With an IBC preset, the maximum fill height is fixed and you enter only the sensor mount height.

## Installation (Marketplace or HACS)

[![Open this repository in the Marketplace or HACS on your Home Assistant instance.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bb12489&repository=mopeka-enhanced&category=integration)

Home Assistant 2026.12.0 or newer is required. Click the badge to open this repository in Marketplace or HACS.

To add it manually through Marketplace:

1. Go to **Settings → Marketplace** and select **Add from link** in the upper-right corner.
2. Enter `https://github.com/bb12489/mopeka-enhanced` as the GitHub link and select **Add**. Marketplace may ask you to connect a GitHub account for a custom repository.
3. Open the repository in Marketplace and select **Install**.

To use HACS instead, open **HACS → Integrations → three-dot menu → Custom repositories**, add the same GitHub URL as an `Integration`, then search for `Mopeka Enhanced` and install it.

Restart Home Assistant after installing this integration because it replaces Home Assistant's built-in `mopeka` integration.

After restart, add or reconfigure your Mopeka devices from **Settings → Devices & services**.

Mopeka Enhanced doesn't configure existing devices with a tank size automatically. Reconfigure a device with a preset or a custom height to enable the fill percentage sensor; enter a custom capacity greater than zero to enable remaining volume for a custom tank.

## Uninstalling (switching back to core Mopeka)

Mopeka Enhanced uses core's `mopeka` domain, so removing it hands your existing devices back to Home Assistant's built-in Mopeka integration. You don't need to delete or re-add any devices. Take a backup first.

1. **Remove the integration package, not the devices.** Uninstall Mopeka Enhanced in Marketplace or HACS (this deletes `custom_components/mopeka`). Leave the Mopeka entries in **Settings → Devices & services** alone. Deleting them removes the devices from core too.
2. **Restart Home Assistant.** Core Mopeka loads the same config entries. Settings only Mopeka Enhanced uses, such as tank preset, custom height, capacity, top-mount, and sensor mount height, stay stored in each entry, and core ignores them.
3. **Clean up the sensors only Mopeka Enhanced provided.** Raw readings from `mopeka-iot-ble` (tank level, temperature, battery, signal strength, reading quality, and so on) use the same entity keys as core, so they should keep their entity IDs and history. Tank fill, tank volume remaining, and the medium and tank preset diagnostics have no core equivalent. They become unavailable and can be removed from **Settings → Entities**. Automations or dashboards that use them need another source, such as a template sensor.

To come back, reinstall Mopeka Enhanced and restart. The settings left in each entry are picked up again.

This path depends on Mopeka Enhanced keeping its config entries readable by core (see "Config entry compatibility" in `agent.md`). It has not been tested on a live install.

## Versions

### Integration version

Releases use calendar versions, `YYYY.MM.DD.N`: the release date plus a counter for that day, starting at 1 (for example `2026.12.20.1`, then `2026.12.20.2` if a second release ships the same day). The manifest `version` equals the release tag without its `v` prefix, so the tag for `2026.12.20.1` is `v2026.12.20.1`. Calendar versions still sort above the old `0.4.x` releases, so HACS and Marketplace offer the update normally.

### `mopeka-iot-ble` version

Mopeka Enhanced registers itself as `mopeka`, so it replaces core's Mopeka integration and is the only manifest asking for `mopeka-iot-ble`. It still shares one Python environment with the rest of Home Assistant, and core 2026.12.0 pins `mopeka-iot-ble==1.0.0` for its own `mopeka` integration.

The manifest declares `mopeka-iot-ble>=1.0.0`: a floor at core's pin, so the library a Home Assistant install already has satisfies it. An exact `==1.0.0` pin is not allowed: hassfest rejects an exact pin of any package core depends on ("pins a package Home Assistant depends on"), because that pin starts a version conflict the day core moves its own pin. CI pins exactly `1.0.0` in `requirements-dev.txt`, so tests run against the library a real 2026.12.0 install uses, and it checks that the manifest floor still equals that pin.

`mopeka-iot-ble` 1.0.0 supports the Pro-200B (device type `0x12`) natively, so the compatibility shim that patched it into 0.8.0 was removed.

When a core release moves its pin, move the manifest floor, `requirements-dev.txt`, `hacs.json`, and the version literals in `.github/workflows/validate.yml` together, after the tests pass against the new library. Dependabot ignores `mopeka-iot-ble` so it never proposes a version core has not adopted.

## Acknowledgment

This custom component builds on the original Mopeka integration from Home Assistant Core. Credit to the original upstream maintainer and codeowner, `@bdraco`, for the core integration foundation.

## Development

The integration code lives in `custom_components/mopeka`. Use Python 3.14 and install the exact pins:

```sh
python -m pip install -r requirements-dev.txt
python -m ruff check custom_components tests tests_integration
python -m ruff format --check custom_components tests tests_integration
python -m mypy
python -m pytest -p no:pytest_homeassistant -q tests
python -m pytest -q tests_integration
```

The two suites run in separate pytest processes. `tests_integration/` uses `pytest-homeassistant`, which imports `fcntl`, so on Windows run it under WSL or Linux.

### Code quality

This integration follows current Home Assistant development guidelines:

- Typed `ConfigEntry` with `runtime_data` (no legacy `hass.data` storage)
- Full config flow support: discovery, manual setup, reconfigure, and options flow
- Diagnostic logging on setup, unload, reload, and other key state transitions
- HA exception hierarchy (`ConfigEntryNotReady`, `HomeAssistantError`) instead of bare asserts for reachable error states
- Static type checking with `mypy` against the real `homeassistant` package, run in CI alongside `ruff`
- Two complementary test suites, both run in CI:
  - `tests/` — fast unit tests covering flow logic, tank math, and edge cases against lightweight stub modules
  - `tests_integration/` — end-to-end tests against a real Home Assistant test harness (`pytest-homeassistant`), covering config entry setup, unload, and reload

## License

This project is released under the MIT license. See `LICENSE`.

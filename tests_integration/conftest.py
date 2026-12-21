"""Fixtures for real Home Assistant end-to-end tests.

These tests run against the actual `homeassistant` package and the
`pytest-homeassistant` test harness (real `hass` fixture, `MockConfigEntry`,
and so on), unlike the stub-based unit tests in `tests/`, which hand-roll
lightweight fakes for `homeassistant.*` and load the integration source
directly via `importlib`.

Kept in a separate top-level directory from `tests/` so pytest never
collects both suites' conftests into the same module: the stub-based suite
mutates `sys.modules` with fake `homeassistant`/`custom_components` entries,
which would corrupt real imports if the two suites shared a session.

The harness registers itself through its pytest11 entry point, and its
`hass` fixture enables custom integrations by default, so this file needs
neither a `pytest_plugins` line nor an autouse `enable_custom_integrations`
wrapper.
"""

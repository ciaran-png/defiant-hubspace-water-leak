# Pull request draft (NOT opened)

- **To:** `Expl0dingBanana/aioafero`, base `main` (the patch applies at `359ecc0`).
- **From:** the fork under `ciaran-png`, branch `feat/water-leak-sensor` (local only, not pushed yet).
- **Commit author:** `ciaran-png`, with GitHub's private no-reply address, so no real email goes public.
- **Size:** 15 files (9 changed, 6 new), 1,987 lines added and 5 removed. About half of the added lines are the
  device dump.
- **Checks run locally:** `tox -e lint`, `tox -e audit` and `tox -e docs` pass; tests on Python 3.12, 3.13 and
  3.14 each ran 1,075 passed at 100 percent coverage (5,468 statements, 0 missed).
- **Why it waits:** it bumps the version to 9.6.0. PR #125 (color-sequence-v2) used the same number; it was
  closed on December 15, 2026 and split into #126 and #127 (both merged, which added an unreleased
  `Version 9.6.0` CHANGELOG section to `main`) and #128 (open). This one goes up after #128 settles, rebased
  onto `main` with its entry folded into that section or moved to whichever version is then free.

---

## Title

Add WaterLeakSensorController for the water-leak-sensor device class

## Body

### Device

The Defiant SWLZ20BWB is a battery-powered water leak, freeze and humidity sensor. It reports the
`water-leak-sensor` device class, which no controller handled, so downstream integrations only saw its parent
device on `bridge.devices`. It deep-sleeps between events and stays awake for about 5 minutes after an event.

The cloud does not report a temperature or humidity reading. It only reports whether each alert is `normal` or
`alerting`.

### What the controller exposes

`bridge.water_leak_sensors` (`WaterLeakSensorController`, model `WaterLeakSensor`):

- Binary sensors, alerting on `alerting`: `water-detected`, `temperature-alert` (freeze), `humidity-alert`.
- Numbers, with ranges from the device functions:
  - `("temperature", "cold-threshold")`: 0 to 40.5, step 0.5, unit `°C` on a Celsius bridge; 32 to 104, step 1,
    unit `°F` on a Fahrenheit bridge (see Fahrenheit below)
  - `("humidity-high-threshold", None)` and `("humidity-low-threshold", None)`: 0 to 100, step 1, unit `%`
  - `("alert-attribute-resend-interval", None)`: 0 to 240, step 1, unit `minutes`
- Selects: `("buzz-pattern", None)` (custom, preset-1, preset-2, preset-3, silent),
  `("humidity-detection-enabled", None)` (on, off), `("silence-alarm", None)` (not-silenced, silence).
- `set_state(device_id, numbers=..., selects=...)` writes them through the usual `update` /
  `update_afero_api` path, the same way `ExhaustFanController` does. Keys the sensor did not report are ignored.
- Battery level, Wi-Fi signal and the MACs stay on `bridge.devices`, like other parent devices. They are not
  duplicated.

The model follows `ExhaustFanController` and adds two fields, `awake` and `last_seen`. Humidity detection and
silence-alarm are selects, following the precedent of `("dark-mode", None)` on humidifiers, because toggles are
only recognised for `power` and `toggle`.

The dump is `tests/v1/device_dumps/water-leak-sensor-SWLZ20BWB.json`, from an anonymized device dump.
`version_data` is set to `null` like the other dumps, because it carried the unit's real device and record ids.
The rest was already anonymized: MACs and SSID are UUIDs, geo is 0/0, the name is generic, and update times
are 0.

### Availability rule

There is no precedent in the library for devices that sleep. The cloud reports `available` as `False` while the
sensor sleeps and `True` only in its awake window, but it keeps serving the last reported states. If the cloud
flag were copied, the sensor would read unavailable most of the day.

The rule:

- `available` on `WaterLeakSensor` is `True` whenever the cloud returns the sensor's states (discovery or poll).
- The parent record on `bridge.devices`, which carries battery level and Wi-Fi signal, follows the same rule.
  `DeviceController` gets one small conditional for the `water-leak-sensor` device class
  (`SLEEPING_DEVICE_CLASSES`); every other class still mirrors the cloud flag.
- The cloud flag is kept in `WaterLeakSensor.awake`, and a change emits an `awake` update. Conclave status
  pushes turn `available` into states that go through the same `update_elem` path, so the rule holds with
  `enable_conclave=True` as well; a test drives `apply_status_change` and `apply_attr_change` to pin this.
- `WaterLeakSensor.last_seen` is the `lastUpdateTime` the cloud reports for its `available` state, as a UTC
  `datetime`. On the bench that timestamp matched the captured wake flip; the dump's times are anonymized to 0,
  so the library treats 0 as unknown (`None`). It is taken from that state only, because local write echoes
  stamp states with the local time.
- If the bridge marks the sensor unavailable after a Forbidden state poll, the next successful state poll or
  discovery sets `available` back to `True`. While state polls stay Forbidden this can flip once per discovery
  interval.

**Limitation:** `available` cannot tell a dead sensor (flat battery, out of Wi-Fi range) from a sleeping one,
because the cloud keeps serving the last states either way. Consumers should watch `last_seen` and the battery
level. I did not add an automatic expiry because the sensor's heartbeat interval is not verified and a wrong
threshold would bring back false unavailability.

This is documented in the controller and model docstrings, the CHANGELOG and on
`docs/user/controllers/water_leak_sensors.rst`.

### Fahrenheit

With `temperature_unit=FAHRENHEIT`, Conclave converts every `temperature`-class value, `cold-threshold`
included, to whole °F (`conclave/events.py`). REST requests carry `units=fahrenheit`; judging by
`portable-ac-f.json`, the cloud then returns temperature states in °F while function ranges stay in °C. The
controller therefore labels the threshold in the bridge's unit and converts its range to whole degrees inside
the °C range, 32 to 104 °F in steps of 1 (rounded inward so the advertised max never exceeds 40.5 °C). After
`adjust_temperature_unit`, the next discovery poll rebuilds the range. Writes are sent as given, with
`units=fahrenheit`, the same way climate setpoints are.

### Testing

`tests/v1/controllers/test_water_leak_sensor.py` drives the real bridge flow from the dump. It covers
initialize, update from new states, sleep/wake transitions (parametrized), `last_seen` including the stale case,
Forbidden then recovery through both discovery and a successful state poll (with the emitted update), Conclave
status and attribute pushes, Fahrenheit initialize, unit change, Conclave conversion and `set_state`, event
emission, and every `set_state` path. The `set_state` cases include unknown keys, keys of the wrong kind, values
unchanged from the current state, an unknown device, and a rejected (400) write. The controller and model
modules reach 100% coverage from this file alone. `tests/v1/models/test_water_leak_sensor.py` covers the model
defaults, and `tests/v1/controllers/test_device.py` covers the `DeviceController` change.

Quality gate, all passing:

- `uv run tox -e lint`: OK
- `uv run tox -e audit`: OK, no known vulnerabilities
- `uv run tox run-parallel -p auto -o --skip-env lint`: OK. py312, py313 and py314 each ran 1075 passed;
  coverage 100% (TOTAL 5468 statements, 0 missed).
- `uv run tox -e docs`: OK

Version bumped to 9.6.0 with a CHANGELOG entry. The controllers index and a new controller page were added.

**Version:** `main` already has an unreleased `Version 9.6.0` CHANGELOG section from #126 and #127. This
entry can fold into that section, or move to 9.7.0 if 9.6.0 has shipped by then. Happy to follow whichever you
prefer.

### Open questions for the maintainer

1. **Availability rule.** Is keeping `available` True and adding `awake` and `last_seen` the shape you want, or
   would you rather handle sleeping devices more generally (for example in the bridge)? Should `available`
   expire after a fixed time without a wake-up?
2. **Fahrenheit.** Conclave's conversion of `cold-threshold` is known from the code. The REST side is inferred
   from the portable AC dumps; I have not confirmed on the bench what the cloud returns and accepts for this
   attribute with `units=fahrenheit`.
3. **Writes while asleep.** I have not verified whether writes are accepted or applied while the sensor
   deep-sleeps, or only during its awake window.
4. **Units are inferred.** The device functions carry only ranges. The `°C`, `%` and `minutes` units come from
   bench testing.
5. **Does the `available` timestamp advance on every wake?** `last_seen` relies on it. If the cloud ever
   omitted `lastUpdateTime` on discovery, `get_afero_device` would fill in the local time and `last_seen` would
   advance on every discovery poll, even for a dead sensor.

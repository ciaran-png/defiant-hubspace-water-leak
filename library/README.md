# library/: water leak sensor support for `aioafero`

`water-leak-sensor.patch` adds a controller for the `water-leak-sensor` device class to
[`aioafero`](https://github.com/Expl0dingBanana/aioafero), the Python library under the Hubspace Home Assistant
integration. Before it, no controller handled this class, so the Defiant `SWLZ20BWB` showed up only as a parent
device with a battery level. The patch applies to `aioafero` at commit `359ecc0` (two commits after release 9.5.0).

Status: prepared locally and tested, **not opened upstream yet**. The patch bumps the version to `9.6.0`.
[`Expl0dingBanana/aioafero` PR #125](https://github.com/Expl0dingBanana/aioafero/pull/125) (per-segment patterns for the sister project) also used
`9.6.0`; it was closed on December 15, 2026 and split into [#126](https://github.com/Expl0dingBanana/aioafero/pull/126) and [#127](https://github.com/Expl0dingBanana/aioafero/pull/127), both merged,
and [#128](https://github.com/Expl0dingBanana/aioafero/pull/128), still open. `main` now has an unreleased `Version 9.6.0` CHANGELOG section from #126 and
#127 (`pyproject.toml` is still `9.5.0`). This patch waits for #128, then gets rebased onto `main`, with its
entry folded into that section or moved to whichever version is then free. The pull request text is in
[`PR-DRAFT.md`](PR-DRAFT.md).

## What it adds

| Name | What it does |
|---|---|
| `bridge.water_leak_sensors` | `WaterLeakSensorController`, one `WaterLeakSensor` per detector |
| `WaterLeakSensor.binary_sensors` | `water-detected`, `temperature-alert` (freeze) and `humidity-alert`; on when the cloud says `alerting` |
| `WaterLeakSensor.numbers` | freeze threshold `("temperature", "cold-threshold")`, `humidity-high-threshold`, `humidity-low-threshold`, `alert-attribute-resend-interval`, with ranges from the device's own function list |
| `WaterLeakSensor.selects` | `buzz-pattern` (custom, preset-1 to preset-3, silent), `humidity-detection-enabled` (on, off), `silence-alarm` (not-silenced, silence) |
| `bridge.water_leak_sensors.set_state(id, numbers=..., selects=...)` | writes thresholds and settings; keys the sensor did not report are ignored |
| `WaterLeakSensor.awake`, `WaterLeakSensor.last_seen` | the sleeping-device rule, below |

Battery level, Wi-Fi signal and the radio addresses stay on `bridge.devices`, like every other parent device.
The cloud reports no temperature or humidity reading for this device, only the alert flags and thresholds
(doc 02). The reading itself is only available locally (doc 04).

## The sleeping-device rule

The detector deep-sleeps between events and is awake for about five minutes after one. The cloud reports
`available` as `False` while it sleeps, and keeps serving the last states. Copying that flag would show the
sensor as unavailable most of the day. `aioafero` had no precedent for a device that sleeps, so the patch sets one:

| Field | Meaning |
|---|---|
| `available` | `True` whenever the cloud returns the sensor's states (discovery or poll). The parent record on `bridge.devices` follows the same rule through one conditional for device classes in `SLEEPING_DEVICE_CLASSES`; every other class still mirrors the cloud flag |
| `awake` | the cloud's own `available` flag. A change emits an `awake` update |
| `last_seen` | the `lastUpdateTime` the cloud reports for that flag, as a UTC `datetime`, or `None` when the cloud gives no time |

Limit, stated in the code and the user docs: `available` cannot tell a dead sensor (flat battery, out of Wi-Fi
range) from a sleeping one, because the cloud serves the last states either way. Watch `last_seen` and the
battery level. No automatic expiry was added: the sensor's heartbeat interval is not verified, and a wrong
threshold would bring the false "unavailable" back.

## Files

15 changed, 6 of them new (1,987 lines added, 5 removed): the controller
`src/aioafero/v1/controllers/water_leak_sensor.py`, the model `src/aioafero/v1/models/water_leak_sensor.py`,
tests for both, the user docs page `docs/user/controllers/water_leak_sensors.rst` and the anonymized device
dump `tests/v1/device_dumps/water-leak-sensor-SWLZ20BWB.json`; changes to the bridge, the device controller
and its tests, the resource types, the controllers index, the changelog and `pyproject.toml`.

## Checks

- The patch applies cleanly to a fresh clone at that commit (`git apply --check`), and the patched tree is
  identical to the branch it was cut from. Re-run 12/12/2026.
- Full test suite on the patched clone: 1,075 passed, 100 percent coverage (5,468 statements, 0 missed).
- The project's own gates on the branch (lint, dependency audit, docs build, tests on Python 3.12, 3.13 and
  3.14) passed when the branch was finished on 12/10/2026.
- The dump comes from `aioafero`'s own anonymizer: device ids, network name and radio addresses are random
  UUIDs, coordinates are 0/0, the name is generic, update times are 0. `version_data` is `null`: in the raw
  capture that field carried the unit's real device and record ids, and none of its values appear in the patch.
- Not done: a live write test. `set_state` is covered by unit tests against the dump, not yet by a write to the
  real detector. Whether the cloud applies a write while the detector sleeps is an open question in the draft.

## Apply

```bash
git clone https://github.com/Expl0dingBanana/aioafero && cd aioafero
git checkout 359ecc0
git apply ../water-leak-sensor.patch
uv sync --extra test && uv run pytest -q
```

## Example

```python
for sensor in bridge.water_leak_sensors.items:
    wet = sensor.binary_sensors["water-detected|None"].value        # True while the cloud says "alerting"
    print(sensor.id, wet, sensor.awake, sensor.last_seen)

await bridge.water_leak_sensors.set_state(
    sensor.id,
    numbers={("humidity-high-threshold", None): 80, ("temperature", "cold-threshold"): 4.5},
    selects={("buzz-pattern", None): "silent"},
)
```

The freeze threshold is in the bridge's temperature unit: 0 to 40.5 in steps of 0.5 on a Celsius bridge, 32 to
104 in whole degrees on a Fahrenheit one. The detector sleeps between events, so a change may only reach it the
next time it wakes.

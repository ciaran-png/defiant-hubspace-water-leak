# 02. What the Hubspace cloud says about this detector

Method: the owner paired the detector to his own Hubspace account, then read how the cloud describes it with
the open-source `aioafero` library and saved the description through the library's own anonymizer. Read-only.
Nothing here needed the housing to be opened. Evidence levels as in doc 01.

Pairing: through the Hubspace phone app over Bluetooth, about 60 seconds, without scanning the QR code
(measured). The detector's Bluetooth advert carries Afero's company id 722 (`0x02D2`), the same as the sister
strip (record).

## 1. Identity

| Field | Value |
|---|---|
| Device class | `water-leak-sensor` |
| Manufacturer | "Defiant" |
| Model | "Water Leak Sensor" |
| Default name, image | "Water Leak Sensor", `water-leak-sensor-icon` |
| Children | none: one device, not a hub with parts |

The retail model number `SWLZ20BWB` does not appear in the cloud record.

## 2. The attributes

Every function in the cloud's list for this device, with the raw attribute number behind it (record: the
anonymized dump in [`../library/`](../library/)).

| Attribute | Cloud function | Type | Values |
|---|---|---|---|
| 1 | `buzz-pattern` | category | `custom` = 0, `preset-1` = 1, `preset-2` = 2, `preset-3` = 3, `silent` = 4 |
| 2 | `silence-alarm` | category | `not-silenced` = 0, `silence` = 1 |
| 200 | `temperature` / `cold-threshold` | number | 0 to 40.5, step 0.5. The freeze alert level, in °C. 4.5 as found |
| 202 | `humidity-high-threshold` | number | 0 to 100, step 1. 85 as found |
| 203 | `humidity-low-threshold` | number | 0 to 100, step 1. 0 as found |
| 204 | `humidity-detection-enabled` | category | `off` = 0, `on` = 1 |
| 205 | `alert-attribute-resend-interval` | number | 0 to 240, step 1. 10 as found; minutes (see below) |
| 401 | `water-detected` | category | `normal` = 0, `alerting` = 1 |
| 402 | `temperature-alert` | category | `normal` = 0, `alerting` = 1 |
| 403 | `humidity-alert` | category | `normal` = 0, `alerting` = 1 |
| 65079 | `battery-level` | number | 0 to 100. A fresh pair of cells read 100 |

The function list carries ranges and no units. `°C`, `%` and minutes are from the bench and the app (derived).

Beside these the record has Afero's usual system states: `available`, `visible`, `direct`, `wifi-ssid`,
`wifi-rssi`, `wifi-steady-state`, `wifi-setup-state`, `wifi-mac-address`, `ble-mac-address`, `scheduler-flags`
and `geo-coordinates`.

As on the sister strip, the product's own attributes (1 to 403) sit in 1 to 1023, the range Afero's
documentation reserves for attributes that belong to a product's microcontroller rather than to a pin of the
radio ([Afero docs, "Define the Device Attributes"](https://afero-docs.readthedocs.io/en/latest/AttrDef/)).
On this board that did not lead to a second chip: no second microcontroller was found (doc 01 section 3), and
the radio's own firmware reads the sensors (doc 03).

## 3. What the cloud does not carry

- **No temperature reading and no humidity reading.** The detector has a real temperature and humidity chip and
  the radio reads it about once a second while awake (doc 03). The cloud gets two flags, `temperature-alert` and
  `humidity-alert`, and the thresholds. The numbers themselves never leave the detector.
- **No motion.** The board has an accelerometer and the manual says shaking the detector wakes it. The function
  list has nothing for motion or tamper.
- **No rope level.** `water-detected` is one bit.

The local takeover (doc 04) reads all three directly.

## 4. A device that sleeps

The detector deep-sleeps between events and stays awake for about five minutes after one (record: manual;
matches the bench).

| State | Behaviour | Evidence |
|---|---|---|
| `available` | `False` while the detector sleeps, `True` only in its awake window. The cloud keeps serving the last reported states either way | measured |
| `available`'s update time | Matched the wake flip seen on the bench | measured (one wake) |
| `direct` | Flips during a Bluetooth link from the phone | measured |

An integration that copies `available` shows this detector as unavailable most of the day. The library patch
in [`../library/`](../library/) keeps the detector available while the cloud serves its states and exposes the
cloud's flag as `awake`, with `last_seen` beside it.

Not verified: whether the cloud accepts a write while the detector sleeps, and when the detector applies it.

## 5. The app's names

| App | Cloud |
|---|---|
| "Alarm Sound": "Alarm 2" | `buzz-pattern` `preset-2` (measured: the app showed Alarm 2 while the cloud read `preset-2`) |
| "Alarm Sound": "No Alarm" | `buzz-pattern` `silent` (derived from the value list; the cloud was not read while it was set) |
| "Humidity Alert" level | `humidity-high-threshold` |
| Push notification "Water detected", then "All Clear" | `water-detected` going `alerting`, then `normal` |
| The button on the detector | silences a sounding alarm for an hour (record: manual). `silence-alarm` is the cloud's side of it |

Set "Alarm Sound" to "No Alarm" before any wet test on a stock unit. With it set the buzzer stayed quiet
through an evening of rope dips, and the "Water detected" notifications still arrived (six that evening).

## 6. Where the thresholds live

In the radio, not in a sensor chip you could reprogram from outside (derived, two observations):

- In the one full capture of a radio start, the radio writes `0x0480` to register `0x06` of the temperature
  chip. In that chip's temperature format (doc 03 section 3) `0x0480` is 4.5 °C, the cloud's `cold-threshold`.
  So the radio appears to push the freeze level down into one of the chip's limit registers by itself.
- Moving the humidity alert level in the app (85 to 71 and back) produced no I2C traffic. The vent sensor ribbon
  was unplugged during that test, so it shows less than it seems to: the radio had no chip to write to.

## 7. Where the community stood (GitHub, read December 2026)

- `aioafero` 9.5.0, the library under the Hubspace Home Assistant integration, has no controller for the
  `water-leak-sensor` device class and no device dump of one. The detector shows up only as a parent device with
  a battery level.
- [`../library/`](../library/) holds a controller, a model, tests and an anonymized dump for it, prepared and
  tested locally. It is not opened upstream yet (see the status note there).

## 8. Privacy of a capture

A raw capture of your own account contains your home coordinates (`geo-coordinates`), your Wi-Fi name, both
radio addresses and the device ids. `aioafero`'s anonymizer replaces the ids, the network name and the
addresses with random UUIDs, sets the coordinates to 0/0 and the update times to 0. **It does not clear
`version_data`**, which carried this unit's real device id and record id. The dump in the patch has
`version_data` set to `null` by hand, and none of that field's values appear anywhere in this package (checked).

Check any dump by hand before sharing it, whatever tool produced it, and run
[`../scripts/audit_no_secrets.py`](../scripts/audit_no_secrets.py) with a file of your own private values over
what you publish.

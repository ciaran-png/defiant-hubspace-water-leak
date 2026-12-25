# 04. Local control: the takeover

Where things stand, what was run on the board, and what is still open. Evidence levels as in doc 01.

## 1. What is settled

- The radio is an ESP32 running Afero's firmware with flash encryption on (doc 01 section 4, measured). A
  replacement firmware will not run on it.
- No second microcontroller was found. The radio reads two I2C chips and one analog line itself (doc 03).
- The 3.3 V rail, the I2C pull-ups and both chips stay powered while the radio is held in reset (doc 01
  section 6, measured).
- The cloud reports alert flags only. It never carries the temperature, the humidity or motion (doc 02).

## 2. The route: hold the radio in reset and read the board from an ESP32 (VERIFIED on the bench, no solder)

One jumper from module Pad 3 (`RST`) to the battery minus tab keeps the stock radio from ever starting. Its pins
float, and an ESP32 DevKit running ESPHome takes its place on the same pads: the two I2C lines and the rope's
sense voltage. Nothing is flashed to the detector and nothing is cut. Pull the jumper and it is a stock
Hubspace detector again.

Config: [`../esphome/swlz20bwb-takeover.yaml`](../esphome/swlz20bwb-takeover.yaml). Bench photo:
`../photos/bench-takeover.jpg`.

## 3. Hookup

Parts: an ESP32 DevKit (30-pin "DevKit V1", `esp32dev`), 1 kOhm resistors, jumper wires and clips. The bench
used clips and held probes on the pads. Solder the leads for anything permanent.

| From | To | Series resistor | Why | Status |
|---|---|---|---|---|
| Module Pad 3 (`RST`) | battery minus tab | none | holds the radio in reset; stays on the whole time | live |
| DevKit `GND` | battery minus tab | none | the one common ground | live |
| DevKit `GPIO21` | module Pad 6 | none | I2C SDA. The board has its own pull-ups | live |
| DevKit `GPIO22` | module Pad 7 | none | I2C SCL | live |
| DevKit `GPIO34` | `J1` pad f | 1 kOhm | rope sense voltage, ADC | live |
| DevKit `GPIO27` | `S1` pad B | 1 kOhm | button, HIGH = pressed (internal pull-down) | mapped, not live |
| DevKit `GPIO25` | module Pad 4 | 1 kOhm | status LED, open drain, LOW = on | mapped, not live |
| DevKit `GPIO26` | `Q2` Leg 2 (base) | 1 kOhm | buzzer tone | open (section 6) |

Not connected: module Pad 5, the DevKit's `3V3` and `VIN` pins, and every other pad. The DevKit runs from USB.
The detector keeps its own cell; one CR123A is enough.

On the bench the two I2C clips sat the other way round (`GPIO22` on Pad 6, `GPIO21` on Pad 7), because the board
lay upside down on the desk, and the config was pinned to match. The published config uses the board's own
order. If both chips stay on "waiting", swap `i2c_sda_pin` and `i2c_scl_pin` in `substitutions:` before you
move a clip.

### Order

1. Flash the DevKit over USB with nothing wired to it. Unplug it.
2. Cell out. Place the reset jumper only.
3. Go/no-go: cell in. The status LED must stay dark: no flicker, no blink. Meter on the round `3V3` pad against
   the battery minus tab: 3.33 V, steady. If the LED plays its wake pattern, Pad 3 is not held. Cell out.
4. Seat the rope's plug fully. Place the other wires.
5. DevKit on USB.
6. Cell in. Both chips come up by themselves within a second.
7. To stop: cell out first, then USB off.

Two rules behind that order:

- **Never cell in with the DevKit wired but unpowered.** The board's pull-ups and the rope line would feed the
  DevKit through its pin protection diodes.
- **Never a half-inserted rope plug with the cell in.** It bridges jack contacts and pulls the 3.3 V rail down
  to about 1.72 V; both I2C chips drop off the bus until the plug is fully in or out (measured).

## 4. Result, Fri 12/11/2026

ESPHome 2026.10.0 on the DevKit, Home Assistant over the native API, radio held in reset throughout.

| Entity | Result | Evidence |
|---|---|---|
| Radio | `LED1` dark the whole run. Round `3V3` 3.33 V by meter | measured |
| "I2C bus status" | `STK(0x0F)=ONLINE \| CHT(0x40)=ONLINE` within a second of each cell insertion, with no reset of the DevKit. Chip ids read `0x23`, and `0x5959` / `0x8315` | live |
| "Temperature", "Humidity" | Hundreds of readings: 22.6 to 23.7 °C (72.7 to 74.6 °F), 41.7 to 53.3 %RH. The stock firmware never reports either | live |
| "Tamper" | Followed the board being moved, across 15 motion events | live |
| "Water level", "Water" | Dry rope 0.14 to 0.30 V, off. Rope into a cup of water: 0.95, 2.37, 3.155 V over about three seconds, flat at 3.155 V for 17 of 17 samples, on. Rope out: back under 0.80 V, off | live |
| "Button", "Status LED", buzzer | Not run | section 6 |

The rope numbers, the thresholds and their margins are in doc 03 section 4.

### Using it in Home Assistant

The detector's own alarm is silent in this mode (section 6), so the alert has to come from Home Assistant. Two
minimal automations, with the entity name the default config produces:

```yaml
automation:
  - alias: Leak alert
    trigger:
      - platform: state
        entity_id: binary_sensor.defiant_leak_sensor_water
        to: "on"
        for:
          seconds: 10          # a real leak stays wet; a half-second noise spike does not
    action:
      - service: notify.notify            # your phone, a speaker, a siren
        data:
          message: "Water detected by the leak sensor."

  - alias: Leak sensor offline
    trigger:
      - platform: state
        entity_id: binary_sensor.defiant_leak_sensor_water
        to: "unavailable"
        for:
          minutes: 2           # long enough to ride out a restart or a firmware update
      - platform: state
        entity_id: binary_sensor.defiant_leak_sensor_sensor_fault
        to: "on"               # a chip stopped answering: missing or very flat cell, loose ribbon
    action:
      - service: notify.notify
        data:
          message: "The leak sensor is offline or reports a fault. A leak might not be reported."
```

The second one covers both silent failures. With the stock radio gone, a dead ESP32 or a lost Wi-Fi link
shows as `unavailable`. A flat or missing cell does not: the ESP32 stays online and the rope line is
expected to read low, which looks dry (derived from the circuit, not measured). "Sensor fault" is there
for a cell that is out or too flat for the chips to answer; it does not cover a rail that only sags
(section 8). It was added after the soldered build and has not been run on a unit yet (section 7).

### The soldered build, Thu 12/17/2026

Same five connections, soldered, with a second DevKit V1 and one CR123A cell. Differences from the table above:

- `RST` is taken from the small solder joint beside gold Pad 3, not from the pad. The gold pad was damaged by
  the iron; these pads lift easily, so keep the heat short.
- `RST` and the DevKit's `GND` both land on the battery minus tab of the empty cell bay.
- Both chips, the rope and the water alert work. A rope in a cup of water read 1.26 to 1.41 V.

**Seen on this build:** the status LED blinks green, which it did not do on the bench, so the stock radio may be
running rather than held in reset. Water, temperature, humidity and motion all work anyway. Two quirks, cause not
proven: a chip now and then misses a one-second poll and comes straight back, and the rope reading has single half-second
spikes to about 1.1 V while dry, enough to flip "Water" on for about three seconds. A wet rope
stays over the trigger the whole time, so the alert above waits for 10 seconds of wet. The published config
now also keeps "Water" off until the reading has been wet for 5 s, with dry gaps under 2 s bridged (section 7).
Single spikes no longer turn it on by that logic; spikes in quick succession can (doc 03 section 4). That has not
been run on this build yet.

## 5. Lessons from getting there

- **A dark board is the sign of success, not of a fault.** With Pad 3 grounded the detector shows nothing at
  all. The round `3V3` pad tells you the board is powered.
- **Clip the I2C pads, and check their order.** The first run, with leads held by hand, got no answer from
  either chip. Clips and the corrected pin order fixed it. Which of the two was at fault that night was not
  isolated.
- **Set the chips up on every appearance, not once at boot.** The first config configured the accelerometer
  only when the DevKit started, so every cell swap needed a press of the DevKit's `EN` button. The published
  config looks for both chips once a second, sets each up when it answers and starts over when a read fails.
- **Clear the accelerometer's latch.** The radio leaves the motion interrupt latched. Read the status, then
  write `0x21` = `0x87`, or the next motion cannot show.
- **A rope that was wet yesterday is not a dry rope.** The first "dry" figure, 0.91 V, came from a braid still
  damp from earlier dips. Bone dry is 0.18 V. Take the dry reading after a day.
- **No series resistors on the I2C lines when driving the bus.** They were on for listening (`../tools/`) and
  came out for the takeover.

## 6. Optional and open: button, LED, buzzer

All three are in the config and their entities start disabled in Home Assistant. None was verified from the
ESP32.

| Part | What is known | What is missing |
|---|---|---|
| Button, `S1` pad B | Meter, 12/10: pad B is tied to 3.3 V while pressed. Config: `GPIO27`, internal pull-down, through 1 kOhm | A press read by the ESP32. If the released level is not a steady 0, add a 10 kOhm pull-down |
| Status LED, Pad 4 | Logger, 12/10: the stock wake pattern (10 Hz flicker, then a 2 Hz blink). Config: `GPIO25`, open drain, through 1 kOhm, LOW = on | Lighting it from the ESP32. Polarity and colour are not confirmed |
| Buzzer, `Q2` | Meter: `Q2` is an NPN (`1AM`) with its emitter at ground; module Pad 5 reaches its base only through capacitor `C12`. Config: `GPIO26` tone output through 1 kOhm to the base, a "Buzzer test" button and a six-step sweep from 2.0 to 4.0 kHz | **Sound.** With probes held by hand on `Q2`'s base, and then on Pad 5, neither the test nor the sweep was audible |

The buzzer result rules nothing out. A probe held on a SOT-23 leg is not a verified contact, the stock tone was
never captured, and 2.7 kHz is a guess. A soldered lead on `Q2` Leg 2 and one sweep would settle it. Until then
a leak in this mode is announced by Home Assistant (a phone notification, a voice assistant, a siren), not by
the detector.

If you drive the buzzer: keep the pin LOW when idle. A steady HIGH holds `Q2` on and puts direct current
through the sounder. The config turns the output off at boot for that reason.

## 7. The published config against the bench build

The file in `../esphome/` is the bench build with the changes below. It passes `esphome config` and
`esphome compile` under ESPHome 2026.10.0 (12/25/2026). It has not itself been flashed.
The last six rows were added after the soldered build and have not been run on any unit. The logic of the chip poll is
tested against a simulated bus ([`../tests/`](../tests/)), which does not show how the real chips answer.

| Change | Bench build | Published file |
|---|---|---|
| I2C pin defaults | `GPIO22` = SDA, `GPIO21` = SCL (clips reversed) | `GPIO21` = SDA (Pad 6), `GPIO22` = SCL (Pad 7) |
| "Water" clear delay | none | `delayed_off: 2s`, ahead of the on delay below |
| Reporting rate | rope level four times a second; chip read and sent every 3 s | rope level on a 50 mV change or every 30 s; chip read every second, sent every 10 s. The detection path (ADC, peak filter, thresholds) is unchanged |
| Entities and names | button, LED, buzzer enabled; bench device name | those four entities disabled by default; device name `defiant-leak-sensor` |
| Chip set-up | a chip counted as online as soon as it answered | online only when its id reads back (`0x23`; `0x5959` and `0x8315`) and every set-up write is acknowledged; a warning is logged if not |
| Sensor fault | none | "Sensor fault" turns on when a chip has not answered for 5 s; "Temperature" and "Humidity" then go to unknown and "Tamper" to off. If a set-up during the fault finds motion, "Tamper" shows it for its usual 5 s hold and goes off again. For the accelerometer only a status read counts as an answer, so the fault clears about a second after its set-up |
| Accelerometer after a short power loss | not noticed; motion stayed off | register `0x11` is checked once a second and the set-up runs again when it is not `0x74` |
| Motion just before a missed poll, or during a DevKit restart | cleared by the set-up, never shown | read before the set-up and shown on "Tamper" |
| "Water" on delay | none | `delayed_on: 5s`, after the clear delay, so a short dip does not hide a leak. The trade-off is in doc 03 section 4 |
| Humidity at full scale | top bit dropped, so raw `0x8000` would show 0 % | 100 % |

## 8. What you give up

- **The Hubspace app and cloud alerts.** The radio never boots while the jumper is on.
- **The detector's own alarm**, until the buzzer is solved. A leak alert now depends on the ESP32, your Wi-Fi
  and Home Assistant all being up. Decide whether that is acceptable where the detector sits.
- **Battery operation of the whole thing.** The cell powers the sensor board only; the DevKit needs USB. Cell
  drain in this mode was not measured, and the config has no battery-level entity.
- **A warning when the cell is flat.** "Water" follows the rope voltage only. With a flat or missing cell the
  ESP32 stays online and the rope line is expected to read low, which looks dry (derived from the circuit, not
  measured). "Sensor fault" is there for a cell that is out or too flat for the chips to answer (section 7); it has
  not been run on a unit yet.
- **A warning when the rail only sags.** "Sensor fault" goes by the two chips answering, and they are rated for much
  less than 3.3 V (down to 1.7 V and 1.35 V by their datasheets). If the wet reading follows the rail in proportion, the
  lowest one (1.26 V) would fall under the 1.05 V trigger at a rail of about 2.75 V, and a leak would read dry with no
  fault shown. This is worked out, not measured: how the rope reading follows the rail, and whether the board's
  converter ever holds a voltage in that range, are not known. Section 10 has the check.
- **The floor contacts**, for now: only the rope input is read.

## 9. Other routes

- **Stay on the cloud.** [`../library/`](../library/) adds the detector to `aioafero`: water, freeze and
  humidity alerts, thresholds, buzzer pattern. The detector stays stock and battery powered. No temperature or
  humidity reading, no motion, and it needs the internet and a Hubspace account.
- **Replace the radio's firmware.** Closed: flash encryption (doc 01 section 4).
- **A smaller, battery-friendly replacement** (an ESP32 that sleeps, powered from the detector's own 3.3 V
  rail). Not tried. It needs the rail's spare current measured first (doc 01 section 7).

## 10. Order of work

1. Done: the bus, both chips and their registers decoded listen-only (doc 03).
2. Done: the rope line found and calibrated, radio asleep and in reset (doc 03 section 4).
3. Done and verified: ESPHome reads temperature, humidity, motion and water with the radio held in reset, and
   recovers from a cell swap by itself.
4. Open: buzzer (a soldered lead and a sweep), button and LED through the ESP32.
5. Open: a run on the unit of what was added after the soldered build (section 7): the chip set-up checks, "Sensor fault", the "Water" on delay, the set-up after a short power loss and motion around a missed poll.
6. Open: "rope unplugged" detection, the floor contacts, a reference check of temperature and humidity.
7. Open: a sagging rail. With the cell out and a bench supply on the battery tabs, lower the supply in steps with the rope wet and note the 3.3 V rail, "Water level", "Water" and "Sensor fault" at each step (section 8).
8. Open: which chip id other units read. Only `0x23` is accepted (doc 03 section 2).
9. Open: the `aioafero` pull request, not opened yet; it waits for PR #128, the last open piece of the split of PR #125 (`../library/`).

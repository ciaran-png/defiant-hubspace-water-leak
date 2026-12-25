<h1 align="center">Defiant Hubspace Smart Water Leak Detector</h1>

<p align="center">
  <b>Teardown, cloud format, library support and a local ESPHome takeover</b><br>
  <sub><code>SWLZ20BWB</code>, the Wireless Battery-Operated Smart Water Leak Detector with 4 ft Sensing Cable sold at Home Depot</sub>
</p>

<p align="center">
  <img alt="ESPHome" src="https://img.shields.io/badge/ESPHome-local%20control-18BCF2">
  <img alt="Home Assistant" src="https://img.shields.io/badge/Home%20Assistant-zero%20cloud-41BDF5">
  <img alt="Status: verified on hardware" src="https://img.shields.io/badge/status-verified%20on%20hardware-2ea44f">
</p>

<p align="center">
  <a href="photos/ha-live-telemetry.png"><img src="photos/web/ha-live-telemetry.jpg" width="860" alt="Bench history plotted from Home Assistant: CHT8315 temperature and humidity, STK8321 motion tamper, and two cup-of-water immersions of the 4 ft sensing cable rising from 0.18 V dry to 3.155 V wet"></a>
  <br>
  <sub>Plotted from the 12/11/2026 Home Assistant state history with the stock radio held in reset: continuous <code>CHT8315</code> temperature and humidity, <code>STK8321</code> motion tamper, and two cup-of-water immersions of the 4 ft sensing cable jumping to <code>3.155 V</code>. Click for full size.</sub>
</p>

<p align="center">
  <a href="photos/board-top.jpg"><img src="photos/board-top.jpg" width="860" alt="Top of the SWLZ20BWB PCB inside the housing: the J1 3.5 mm sensing-cable jack, S1 button, U5 accelerometer, H1 buzzer, J4 sensor ribbon header and the LA02301 radio module (QR code painted over)"></a>
  <br>
  <sub>The detector board (<code>P-SS-A10-01A-A V2.0</code>), top side. Module QR code painted over.</sub>
</p>

## Quick start

You need any plain ESP32 dev board (powered over USB), one `1 kΩ` resistor (plus up to three optional `1 kΩ` resistors if you wire the button, status LED or buzzer transistor), one `CR123A` cell in the detector's battery bay, jumper wires and ESPHome (the Home Assistant add-on or the CLI). Nothing is flashed to the stock Afero radio: holding `Pad 3` (`RST`) to `GND` keeps it off while the detector's always-on `3.33 V` supply powers the onboard sensors, so removing one jumper restores the detector to stock.

<p align="center">
  <a href="photos/bench-takeover.jpg"><img src="photos/bench-takeover.jpg" width="680" alt="The SWLZ20BWB on the bench with jumper leads held on the pads, one CR123A installed and the 4 ft braided sensing cable plugged into J1"></a>
  <br>
  <sub>Live no-solder bench verification on 12/11/2026: one CR123A cell installed, the 4 ft sensing cable seated in <code>J1</code>, stock radio held in reset and an ESPHome ESP32 reading both I2C chips and the water rope directly. Module QR code painted over.</sub>
</p>

[![Open your Home Assistant instance and show the ESPHome add-on.](https://my.home-assistant.io/badges/supervisor_addon.svg)](https://my.home-assistant.io/redirect/supervisor_addon/?addon=5c53de3b_esphome)

1. Leave ESP32 `3V3` and `VIN` unconnected, keep the `CR123A` cell **out**, and push the 4 ft sensing rope plug **all the way into `J1`** until it clicks. Wire the five core connections shown in the [wiring map](#local-control) (if you want a quick go/no-go check first, place only the `Pad 3` reset jumper and pop the cell in: `LED1` stays dark while `Round 3V3` and `Pads 6`/`7` hold `3.33 V`; pull the cell back out before landing the rest):
   - Module `Pad 3` (`RST`) to the battery minus (`-`) spring tab (holds the stock radio off)
   - ESP32 `GND` to the battery minus (`-`) spring tab (the single shared ground)
   - ESP32 `GPIO21` straight to module `Pad 6` (`I2C SDA`, onboard `4.69 kΩ` pull-up)
   - ESP32 `GPIO22` straight to module `Pad 7` (`I2C SCL`, onboard `4.69 kΩ` pull-up)
   - ESP32 `GPIO34` through a `1 kΩ` resistor to `J1 pad f` (bottom-right solder pad of the 3.5 mm rope jack)
2. In ESPHome, add a new device and paste this. It pulls the full configuration and hot-plug I2C setup from this repo:

   ```yaml
   substitutions:
     device_name: defiant-leak-sensor
     friendly_name: Defiant Leak Sensor

   packages:
     leak: github://ciaran-png/defiant-hubspace-water-leak/esphome/swlz20bwb-takeover.yaml@main
   ```

   Put `wifi_ssid`, `wifi_password`, `api_encryption_key` and `ota_password` in your ESPHome `secrets.yaml` ([example](esphome/secrets.example.yaml)). If `I2C bus status` stays on `waiting`, your `Pad 6` and `Pad 7` leads may be reversed; swap `i2c_sda_pin` and `i2c_scl_pin` under `substitutions:` without moving the clips.
3. Plug the ESP32 into USB and flash it once (later updates go over Wi-Fi), then pop one `CR123A` cell into either battery bay. Within one second the hot-plug loop detects and configures both I2C chips (`STK(0x0F)=ONLINE | CHT(0x40)=ONLINE`) with no manual reset needed.
4. Home Assistant discovers the sensor automatically under **Settings > Devices & services > Discovered**; click **Add**:

   [![Open your Home Assistant instance and start setting up ESPHome.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=esphome)

## What this is

One package for the Defiant Wireless Battery-Operated Smart Water Leak Detector with 4 ft Sensing Cable (`SWLZ20BWB`, Home Depot Internet `#338277757`) sold under the Hubspace brand. It covers what is inside the housing, how the Hubspace cloud represents sleeping battery sensors, working `aioafero` library code for the `water-leak-sensor` device class, the decoded I2C register traffic and water-rope voltage divider, and a hardware-verified ESPHome local takeover.

**Teardown, I2C and rope decoding, library controller and local takeover by Ciarán Trevino ([@ciaran-png](https://github.com/ciaran-png)).**

> **Privacy notice.** Nothing here contains a firmware dump, a device id, a MAC address, a setup code,
> account data, LAN addresses or image metadata. Every photo has its QR code and setup code painted over and all
> EXIF/XMP/PNG metadata stripped. All findings come from the owner's own hardware and own account.
> `scripts/audit_no_secrets.py` checks every file in the repository against generic patterns and against a
> private-values file kept outside the tree. It runs on every push, with its tests and an `esphome config` check.

## Highlights

- **Continuous temperature and humidity readings.** The Hubspace cloud reports these only as `normal` / `alerting` flags, plus the threshold numbers. The detector carries a Sensylink `CHT8315` sensor (`0.03125 °C` resolution); reading `Pads 6` and `7` directly over ESPHome streams real-time `°C` / `°F` and `%RH` into Home Assistant.
- **Local control with zero cloud, reversible by lifting one wire.** Grounding module `Pad 3` (`RST`) holds the flash-encrypted Leedarson `LA02301` (`ESP32-U4WDH`) radio off (`LED1` dark) while the board's always-on `3.33 V` supply keeps powering both I2C sensors and the 4 ft water-sensing divider. Nothing on the module is erased or reflashed.
- **Hot-plug I2C setup.** A 1 Hz loop in [`esphome/swlz20bwb-takeover.yaml`](esphome/swlz20bwb-takeover.yaml) polls `0x0F` (`STK8321`-class accelerometer, chip ID `0x23`) and `0x40` (`CHT8315`, ID `0x5959` / `0x8315`), writes their operating registers whenever a battery goes in, and clears latched motion interrupts on `0x0F` automatically.
- **4 ft water-sensing cable characterized across dry, damp and submerged states.** `J1 pad f` reads `0.14` to `0.30 V` (`0.181 V` average) with a bone-dry 4 ft braided cable seated, about `0.91 V` while residual moisture dries out of the braid, `1.64` to `1.66 V` on a tip dip, and `3.155 V` flat (at the ESP32 12 dB ADC ceiling) with the cable in a cup of water. The `0.95 V` / `1.05 V` thresholds sit `0.04 V` above the highest dry reading (`0.91 V`, damp braid) and `0.21 V` below the lowest wet reading (`1.26 V`, soldered build).
- **Cloud library support built and tested.** [`library/water-leak-sensor.patch`](library/water-leak-sensor.patch) adds `WaterLeakSensorController` and a sleeping-device availability model (`available`, `awake`, `last_seen`) to [`aioafero`](https://github.com/Expl0dingBanana/aioafero), passing 1,075 tests at 100% statement coverage.

## Inside the detector

<table>
  <tr>
    <td align="center" width="33%">
      <a href="photos/enclosure-top.jpg"><img src="photos/enclosure-top.jpg" width="260" alt="Top cover of the Defiant SWLZ20BWB beside the inner battery cover and two CR123A cells"></a><br>
      <sub><b>Housing and parallel cells.</b> Two <code>CR123A</code> bays wired in parallel; a single cell runs the entire board.</sub>
    </td>
    <td align="center" width="33%">
      <a href="photos/enclosure-bottom-label.jpg"><img src="photos/enclosure-bottom-label.jpg" width="260" alt="Bottom rating label of the SWLZ20BWB showing IP54, CR123A*2 3V and FCC ID 2AB2Q-LA02301 with setup sticker painted over"></a><br>
      <sub><b>Bottom label.</b> <code>SWLZ20BWB</code>, <code>IP54</code>, <code>FCC ID: 2AB2Q-LA02301</code>. Setup QR and code painted over.</sub>
    </td>
    <td align="center" width="33%">
      <a href="photos/board-with-cht8315-ribbon.jpg"><img src="photos/board-with-cht8315-ribbon.jpg" width="260" alt="Inner bridge removed, revealing the kapton flex ribbon J4 and the CHT8315 sensor board under the vent holes"></a><br>
      <sub><b>Vent daughterboard.</b> Kapton flex ribbon <code>J4</code> carries I2C to the <code>CHT8315</code> (<code>0x40</code>) behind the top grille.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="33%">
      <a href="photos/closeup-module-pads.jpg"><img src="photos/closeup-module-pads.jpg" width="260" alt="Close-up of the LA02301 2920 shield and its 9 left-hand pads, plus FAC, T3, 3V3 and RX2"></a><br>
      <sub><b><code>LA02301</code> and 9-pad row.</b> <code>Pad 3</code> = <code>RST</code>, <code>Pad 4</code> = LED, <code>Pad 5</code> = AC buzzer, <code>Pad 6</code> = <code>SDA</code>, <code>Pad 7</code> = <code>SCL</code>, <code>Pad 8</code> = <code>TX0</code>.</sub>
    </td>
    <td align="center" width="33%">
      <a href="photos/closeup-j1-s1-q2.jpg"><img src="photos/closeup-j1-s1-q2.jpg" width="260" alt="Close-up of the 3.5 mm sensing-cable jack J1, tactile button S1, LED1, U5 accelerometer, buzzer H1 and transistor Q2"></a><br>
      <sub><b>Analog and IMU side.</b> 3.5 mm jack <code>J1</code> (<code>pad f</code> = water sense), button <code>S1</code>, <code>U5</code> (<code>STK8321</code>-class), buzzer <code>H1</code> and <code>Q2</code>.</sub>
    </td>
    <td align="center" width="33%">
      <a href="photos/board-bottom.jpg"><img src="photos/board-bottom.jpg" width="260" alt="Bottom of the SWLZ20BWB PCB showing the parallel battery blades, U2/L1 supply, D6 diode and 7-pad factory test cluster"></a><br>
      <sub><b>Bottom side.</b> Always-on <code>3.33 V</code> supply (<code>U2</code>/<code>L1</code>), sense front-end, <code>D6</code> and <code>EN1 FAC1 RX1 TX1 RST1</code> pads. QR painted over.</sub>
    </td>
  </tr>
</table>

## The finished build

<table>
  <tr>
    <td align="center" width="50%"><a href="photos/box-open.jpg"><img src="photos/box-open.jpg" width="400" alt="Open 3D-printed box: the detector's gray base with its board, one CR123A cell and the sensing cable plugged in, beside an ESP32 DevKit V1 joined by soldered wires"></a><br><sub><b>Open.</b> Detector on one side, ESP32 on the other.</sub></td>
    <td align="center" width="50%"><a href="photos/box-closed.jpg"><img src="photos/box-closed.jpg" width="400" alt="The closed black box with vent slots in the lid, the white sensing cable and a USB cable leaving one side"></a><br><sub><b>Closed.</b> Sensing cable and USB leave the same side.</sub></td>
  </tr>
</table>

Soldered and boxed on 17 December 2026. The print files are in [`enclosure/`](enclosure/).

## Local control

Unlike the two-chip [EcoSmart RGBIC LED controller](https://github.com/ciaran-png/ecosmart-hubspace-rgbic), the `SWLZ20BWB` has no separate host MCU: the `LA02301` (`ESP32-U4WDH`) talks directly to the two I2C sensors on `Pads 6` and `7` and reads the passive analog water-rope divider from `J1`. Holding `Pad 3` (`RST`) tied to the battery minus (`-`) tab disables the stock radio while leaving the `3.33 V` regulator, the `4.69 kΩ` I2C pull-ups and the `J1` rope bias network powered. Full details are in [doc 03](docs/03-I2C-SENSORS-AND-WATER-ROPE.md) and [doc 04](docs/04-LOCAL-CONTROL-TAKEOVER.md).

<p align="center">
  <a href="photos/wiring-esp32-takeover.png"><img src="photos/web/wiring-esp32-takeover.jpg" width="860" alt="Wiring map: USB-powered ESP32 DevKit, 1 kOhm series resistor, and connection points on the SWLZ20BWB board"></a>
  <br>
  <sub>ESPHome takeover wiring map. Click for the full-size PNG. On the bench these connections were verified with jumper clips and probes (zero solder); soldering is recommended for a permanent install.</sub>
</p>

### 4 ft water-sensing cable levels (`J1 pad f` through `1 kΩ` to `GPIO34`)

| Rope state | Voltage | `Water` binary sensor | Notes |
|---|---|---|---|
| Bone-dry 4 ft rope, fully seated | `0.142` to `0.296 V` (`0.181 V` avg) | `off` | Bench verified in reset (`12/11/2026`); settles at the ESP32 `0.142 V` ADC floor |
| Damp braid drying after an earlier dip | about `0.91 V` | `off` | Metered with radio asleep (`12/10/2026`); stays below the `0.95 V` clear threshold |
| Rope in a cup of water, soldered build | `1.26` to `1.41 V` | `on` (`>= 1.05 V`) | Read live on the finished unit (`12/17/2026`), lower than the bench readings below, so the thresholds came down |
| Rope tip dipped in water | `1.64` to `1.66 V` | `on` (`>= 1.05 V`) | Metered with radio asleep (`12/10/2026`); Hubspace cloud logged `"Water detected"` on the same dip |
| Rope submerged in a cup of water | `3.155 V` flat | `on` (`>= 1.05 V`) | Bench verified in reset (`12/11/2026`); wicks up over ~3 s to the `3.155 V` ESP32 ADC ceiling |
| Rope unplugged (empty jack) | Floats on 60 Hz hum | Keep rope seated | `J1 pad f` is high-Z when unplugged and its peak filter can cross `1.05 V`; **never leave the 3.5 mm plug half-inserted** (bridges internal jack springs and pulls the `3.3 V` rail down to `~1.72 V`) |

### Home Assistant entities

With the default `friendly_name: Defiant Leak Sensor` (which Home Assistant slugifies into the entity IDs below), [`esphome/swlz20bwb-takeover.yaml`](esphome/swlz20bwb-takeover.yaml) exposes:

| Entity | Verification | What it does |
|---|---|---|
| `binary_sensor.defiant_leak_sensor_water` `"Water"` | Verified live, except the `5 s` on-delay and the bridging of dry gaps | Moisture alert (`on` after `5 s` at `>= 1.05 V`, `off` after `2 s` below `0.95 V`; a shorter dry gap does not restart the `5 s`). The on-delay is there for the brief dry-rope spikes seen on the soldered build ([What you give up](#what-you-give-up)) |
| `sensor.defiant_leak_sensor_temperature` `"Temperature"` | Verified live | Continuous room temperature from `CHT8315` (`0x40`, `0.03125 °C` steps) |
| `sensor.defiant_leak_sensor_humidity` `"Humidity"` | Verified live, except full scale | Continuous relative humidity from `CHT8315` (`0x40`, 15-bit `%RH`, `100 %` at full scale) |
| `binary_sensor.defiant_leak_sensor_tamper` `"Tamper"` | Verified live, except after a short power loss or a missed poll | Any-motion slope interrupt from `STK8321` (`0x0F`, `5 s` hold, auto-cleared latch) |
| `sensor.defiant_leak_sensor_water_level` `"Water level"` | Verified live | Diagnostic rope ADC voltage (`V`, published on `50 mV` change or every `30 s`) |
| `sensor.defiant_leak_sensor_i2c_bus_status` `"I2C bus status"` | Verified live | Diagnostic hot-plug state: `STK(0x0F)=ONLINE \| CHT(0x40)=ONLINE` (or `waiting`) |
| `binary_sensor.defiant_leak_sensor_sensor_fault` `"Sensor fault"` | Not run on hardware yet | Diagnostic: `on` when either I2C chip has not answered for `5 s` (cell missing or too flat for the chips, loose ribbon or wire). `Temperature` and `Humidity` then go to `unknown` and `Tamper` to `off` |
| `binary_sensor.defiant_leak_sensor_status` `"Status"` | Verified live | ESPHome connection health (`on` while connected to Home Assistant) |
| `sensor.defiant_leak_sensor_wifi_signal` `"WiFi signal"` | Verified live | Companion ESP32 Wi-Fi RSSI (`dBm`) |
| `sensor.defiant_leak_sensor_uptime` `"Uptime"` | Verified live | Companion ESP32 uptime (`s`) |
| `binary_sensor.defiant_leak_sensor_button` `"Button"` | Mapped (disabled by default) | Optional `GPIO27` through `1 kΩ` to `S1 pad B` (`HIGH` = pressed, metered on bench) |
| `light.defiant_leak_sensor_status_led` `"Status LED"` | Mapped (disabled by default) | Optional `GPIO25` through `1 kΩ` to `Pad 4` (open-drain; wake pattern logged, polarity inferred and not metered) |
| `button.defiant_leak_sensor_buzzer_test` and `_buzzer_frequency_sweep` | Open item (disabled by default) | Optional `GPIO26` through `1 kΩ` to `Q2` Leg 2 (base; `Pad 5` reaches it via `C12`). Held no-solder probes made no sound on the bench ([doc 04 section 6](docs/04-LOCAL-CONTROL-TAKEOVER.md)) |

### What you give up

Read [doc 04 section 8](docs/04-LOCAL-CONTROL-TAKEOVER.md) before replacing a safety alarm in service:

- **No local siren on the unit.** Because the onboard buzzer drive is still an open item and the stock radio is held in reset, all audible and mobile leak alerts must be configured in Home Assistant (for example, voice announcements, smart speakers and critical phone notifications), along with an automation alerting if `Status` turns `unavailable` or `Sensor fault` turns `on`.
- **USB-tethered companion ESP32.** The companion ESP32 runs continuously on Wi-Fi from `5 V` USB power, while the detector's `CR123A` cell powers only the micropower sensors and analog rope divider.
- **4 ft sensing cable only (housing floor contacts not wired).** Water sensing in this takeover reads the 4 ft braided cable on `J1 pad f` (daisy-chainable with additional sensing cables); the two metal studs on the bottom of the plastic housing are not wired into the ESP32.
- **No Hubspace app notifications** while `Pad 3` (`RST`) is grounded.
- **Brief dry-rope spikes on the soldered build.** On the soldered unit a dry rope has shown single half-second spikes to about `1.1 V`, over the `1.05 V` trigger, which turned `Water` on for about three seconds. The cause is not proven. A wet rope stays over the trigger, so the config now turns `Water` on only after `5 s` of wet (`water_on_seconds`). Dry gaps under `2 s` are bridged, so a leak whose reading dips is still reported; the cost is that spikes in quick succession, or one wet burst of about `2.6 s`, can also turn it on ([doc 03 section 4](docs/03-I2C-SENSORS-AND-WATER-ROPE.md)). That delay was added afterwards and has not been run on a unit yet, so the example automation in [doc 04 section 4](docs/04-LOCAL-CONTROL-TAKEOVER.md) still waits for 10 seconds of `on`. On the same unit the status LED blinks green, which it did not do on the bench, so the stock radio may be running there rather than held in reset.
- **A flat or missing cell looks dry.** `Water` follows the rope voltage only, and the rope is fed from the detector's `3.3 V` rail. Without the cell the ESP32 stays online and `Water` is expected to stay `off` (derived from the circuit, not measured). `Sensor fault` is there for a cell that is out or too flat for the chips to answer: it turns `on` when a chip has not answered for `5 s`, and the stale `Temperature`, `Humidity` and `Tamper` values are cleared. It was added after the soldered build and has not been run on a unit yet: pull the cell once and check that it turns `on` before you rely on it. It does not cover a `3.3 V` rail that sags while both chips still answer; a wet rope could then read dry with no fault shown (worked out, not measured, [doc 04 section 8](docs/04-LOCAL-CONTROL-TAKEOVER.md)).

## Findings at a glance

| Question | Answer | Where |
|---|---|---|
| What runs the detector? | A single MCU: Leedarson `LA02301` (`FCC ID: 2AB2Q-LA02301`), an Espressif `ESP32-U4WDH` (rev 3, 4 MB internal flash) running Afero firmware `2.6.1.32` (`leak_sensor_release_gke-thd_afl`) | [doc 01](docs/01-HARDWARE-TEARDOWN.md) |
| Can the stock module be reflashed? | Not with plaintext firmware: flash encryption is enabled (`0` plaintext flashes remaining). Holding `Pad 3` (`RST`) low sidesteps it without modifying flash | [doc 01](docs/01-HARDWARE-TEARDOWN.md) |
| Is there a second host MCU? | No. An I2C sniff of `Pads 6` and `7` (~94 kHz) showed the `LA02301` is the sole master talking directly to `0x0F` and `0x40` | [doc 01](docs/01-HARDWARE-TEARDOWN.md), [doc 03](docs/03-I2C-SENSORS-AND-WATER-ROPE.md) |
| What are the two I2C chips? | `0x40`: Sensylink `CHT8315` temp/RH sensor (`0xFE=0x5959`, `0xFF=0x8315`) on the `J4` vent flex ribbon. `0x0F`: Sensortek `STK8321`-class 3-axis accelerometer (`0x00=0x23`) on the main PCB (`U5`) | [doc 03](docs/03-I2C-SENSORS-AND-WATER-ROPE.md) |
| Does the stock cloud report temperature or humidity? | No: only binary `temperature-alert` (`402`) and `humidity-alert` (`403`) states plus thresholds (`200`, `202`, `203`). Local I2C takeover is the only way to get actual `°C` / `°F` and `%RH` readings | [doc 02](docs/02-CLOUD-ATTRIBUTES.md) |
| Why does a naive cloud integration show `unavailable` most of the day? | The cloud sets `available: false` whenever the battery sensor deep-sleeps while still serving cached states. `library/` keeps `available: true` and tracks `awake` and `last_seen` separately | [doc 02](docs/02-CLOUD-ATTRIBUTES.md), [`library/`](library/) |
| Does `aioafero` support `water-leak-sensor`? | Built and tested in [`library/water-leak-sensor.patch`](library/water-leak-sensor.patch): `WaterLeakSensorController`, scrubbed fixture, 1,075 passing tests at 100% coverage (not opened upstream yet; it waits for the open [`Expl0dingBanana/aioafero` PR #128](https://github.com/Expl0dingBanana/aioafero/pull/128), the last piece of the split of #125) | [`library/`](library/) |
| Does the `3.3 V` rail stay alive with `RST` grounded? | Yes, verified on hardware. `Round 3V3` holds `3.33 V` (`3.165 V` at the ESP32 12 dB ADC ceiling) and `Pads 6`/`7` keep their `4.69 kΩ` pull-ups while `LED1` stays dark | [doc 04](docs/04-LOCAL-CONTROL-TAKEOVER.md) |
| How does the 4 ft water cable work? | Passive DC voltage divider on `J1`: water between the braid conductors pulls `pad a` down (`3.05 V` damp-dry to `2.28–2.33 V` wet) and pulls `pad f` up (`0.181 V` bone-dry avg, `0.91 V` damp, `1.64–1.66 V` tip dip, `3.155 V` submerged) | [doc 03](docs/03-I2C-SENSORS-AND-WATER-ROPE.md) |
| What remains open? | Audible onboard buzzer drive via soldered lead (`Q2` / `Pad 5`), end-to-end DevKit checks of `S1` button and `Pad 4` LED, housing floor-stud wiring, and empty-jack pull-down biasing | [doc 04](docs/04-LOCAL-CONTROL-TAKEOVER.md) |

## Layout

- [`docs/01-HARDWARE-TEARDOWN.md`](docs/01-HARDWARE-TEARDOWN.md): PCB architecture, power supply, `LA02301` boot facts, complete pin map with evidence levels, and retracted early hypotheses.
- [`docs/02-CLOUD-ATTRIBUTES.md`](docs/02-CLOUD-ATTRIBUTES.md): Hubspace `water-leak-sensor` attribute map, deep-sleep availability behavior, and freeze-threshold correlation.
- [`docs/03-I2C-SENSORS-AND-WATER-ROPE.md`](docs/03-I2C-SENSORS-AND-WATER-ROPE.md): `CHT8315` (`0x40`) and `STK8321` (`0x0F`) register maps, conversion formulas, and `J1` 4 ft water-cable voltage measurements.
- [`docs/04-LOCAL-CONTROL-TAKEOVER.md`](docs/04-LOCAL-CONTROL-TAKEOVER.md): ESPHome wiring, power sequencing, hot-plug setup design, live bench results, differences from the raw bench YAML, and open items.
- [`esphome/swlz20bwb-takeover.yaml`](esphome/swlz20bwb-takeover.yaml): standalone and remote-package ESPHome configuration, with placeholder secrets in [`esphome/secrets.example.yaml`](esphome/secrets.example.yaml).
- [`enclosure/`](enclosure/): printable box for the detector and the ESP32 (STL).
- [`library/`](library/): `aioafero` `WaterLeakSensorController` patch, scrubbed device dump (`version_data: null`), tests (100% coverage) and upstream PR draft.
- [`tools/`](tools/): listen-only UART and I2C capture scripts used for this work.
- [`photos/`](photos/): teardown macros, bench photo, plotted Home Assistant bench history and wiring map (QR/setup codes painted over, all metadata stripped).
- [`scripts/audit_no_secrets.py`](scripts/audit_no_secrets.py): pre-publish audit for home paths, LAN/Tailscale IPs and host names, hardware addresses, UUIDs, Afero IDs, setup codes, capture, key and firmware files, and image metadata.
- [`tests/`](tests/): tests for the audit and for the logic of the ESPHome config (its chip poll is compiled with the system's C++ compiler and run against a simulated bus), run with `pip install -r requirements_test.txt` and `pytest`.

## Safety and power order

The detector runs off `3.0 V` lithium `CR123A` cells (zero mains voltage), while the companion ESP32 runs off `5 V` USB:

1. **Leave ESP32 `3V3` and `VIN` unconnected** while a `CR123A` cell is installed so USB power and battery power never feed the same `3.3 V` rail.
2. **Seat the 3.5 mm sensing-cable plug all the way into `J1` first** before inserting the `CR123A` cell. A half-inserted metal barrel bridges internal `J1` contacts and pulls the `3.3 V` rail down to `~1.72 V`.
3. **Power-up order:** ESP32 USB on first, then `CR123A` in. **Shutdown order:** pull `CR123A` out first, then unplug ESP32 USB (prevents the sensor board's `3.3 V` I2C pull-ups on direct `GPIO21`/`GPIO22` from back-feeding an unpowered ESP32 through its pin diodes).

## Status

Hardware teardown, I2C protocol decode (`CHT8315` at `0x40` and `STK8321`-class IMU at `0x0F`), 4 ft water-rope analog calibration (`J1 pad f`), `aioafero` `WaterLeakSensorController` patch (1,075 tests, 100% coverage), and wired ESPHome local takeover into Home Assistant verified on live hardware, December 2026. The published [`esphome/swlz20bwb-takeover.yaml`](esphome/swlz20bwb-takeover.yaml) validates and compiles cleanly under ESPHome 2026.10.0 and folds in four small cleanups over the raw bench YAML (throttled `Water level` reporting, `delayed_off: 2s` on `Water`, `disabled_by_default` on optional unverified entities, and canonical `GPIO21`/`GPIO22` pin defaults; see [doc 04 section 7](docs/04-LOCAL-CONTROL-TAKEOVER.md)). Added after the soldered build and not yet run on any unit: the id and write checks at chip set-up, the `Sensor fault` entity, the `5 s` on-delay of `Water`, the accelerometer's set-up again after a short power loss, motion latched before a missed poll and `100 %` humidity at full scale. See the [changelog](CHANGELOG.md).

## Trademarks

This project is not affiliated with or endorsed by The Home Depot, Defiant, Hubspace, Afero or Leedarson. Names are used only to identify the hardware.

## Credits

Teardown, decoding, library controller and local takeover by Ciarán Trevino ([@ciaran-png](https://github.com/ciaran-png)).

Cloud library support builds on [`aioafero`](https://github.com/Expl0dingBanana/aioafero) by Expl0dingBanana.

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Ciarán Trevino. The patches under `library/` are for [`aioafero`](https://github.com/Expl0dingBanana/aioafero), which is MIT licensed as well.

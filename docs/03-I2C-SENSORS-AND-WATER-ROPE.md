# 03. The two I2C sensors and the water rope

What the detector senses with, how the stock radio talks to each part, and the numbers a replacement needs.
Evidence levels as in doc 01. Dates are December 2026.

## 1. The bus

| Item | Finding | Evidence |
|---|---|---|
| Lines | Module Pad 6 = SDA, Pad 7 = SCL | measured (clean decodes with a listen-only sniffer), then live |
| Speed | About 94 kHz clock | measured |
| Pull-ups | 4.69 kOhm from each line to the 3.3 V rail, on the board. They stay up with the radio in reset | measured |
| Devices | Two: `0x0F` and `0x40` (7-bit). No third address ever appeared | measured |
| Radio's rhythm | About one poll a second while awake. During an alarm, bursts 35 to 270 ms apart (median 136 ms; taken through a serial bridge that may have dropped bytes) | measured |
| Vent ribbon out | `0x40` never answers. The radio keeps asking, 4 to 5 times a second, and gets NACK | measured |

How it was found: Pads 6 and 7 are printed `TX1` and `RX1`, and were first treated as a serial line. A serial
adapter on Pad 7 saw one stray byte a second, and a wall of `0xF0` at 921600 baud during an alarm. That is a
clock, not data. A spare ESP32 with two plain inputs then decoded both lines as I2C ([`../tools/`](../tools/)).

## 2. `0x0F`: Sensortek STK8321-class accelerometer (motion, tamper)

Register `0x00` reads `0x23`, the chip id of the STK8321/STK8323 family (measured). The manual says shaking the
detector wakes it; this chip's interrupt is the likely cause (derived).

### What the radio writes at start

Captured from a cell insertion. The radio reads each register, then writes it:

| Order | Register | Read | Written | Our reading of the STK832x map |
|---|---|---|---|---|
| 1 | `0x16` | `00` | `07` | slope (any-motion) interrupt on, X, Y and Z |
| 2 | `0x2A` | `02` | `04` | not verified |
| 3 | `0x19` | `00` | `04` | slope interrupt routed to the `INT1` pin |
| 4 | `0x21` | `00` | `07` | interrupt latched |
| 5 | `0x28` | `14` | `FF` | slope threshold |
| 6 | `0x11` | `00` | `74` | power mode; bits not verified |
| 7 | `0x27` | `00` | `00` | not verified |
| 8 | `0x21` | `07` | `87` | latch reset bit: clears a pending interrupt. Reads back `07` |

Then it reads back: `0x09`=`00`, `0x0F`=`03`, `0x11`=`74`, `0x16`=`07`, `0x17`=`00`, `0x19`=`04`, `0x1A`=`00`,
`0x20`=`05`, `0x21`=`07`, `0x2A`=`04`, `0x27`=`00`, `0x28`=`FF`, `0x3D`=`00`, `0x3E`=`00`. `0x0F`=`03` is the
+-2 g range. `0x20`=`05` is the interrupt pin's electrical setup (bits not verified).

The right-hand column is a reading of the public register map, checked against the capture only where the
capture can check it (the chip id, the order, the read-backs). Where `INT1` goes on the board is not traced.

### What the takeover does

| Step | Detail | Evidence |
|---|---|---|
| Set-up | Nine writes: `0x0F`=`03`, `0x16`=`07`, `0x2A`=`04`, `0x19`=`04`, `0x20`=`05`, `0x21`=`07`, `0x28`=threshold, `0x11`=`74`, then `0x21`=`87` last | live |
| Online check | The chip counts as online only when `0x00` reads `0x23`, `0x09` can be read and all nine writes are acknowledged. If not, a warning is logged and the set-up is tried again a second later | added after the soldered build, not run on a unit |
| Motion before a missed poll | The set-up reads `0x09` before its writes clear it. Not zero = motion that was latched before a missed poll, or while the DevKit restarted, and "Tamper" turns on | added after the soldered build, checked against a simulated bus, not run on a unit |
| Set-up check | Once a second, read `0x11`. Anything but `0x74` means the chip lost power between two polls and is back at its defaults (motion interrupt off), so the set-up runs again. A motion latched before the power loss is gone. The read-back of `74` is from the radio's capture above, not from the takeover | added after the soldered build, checked against a simulated bus, not run on a unit |
| Differences from the radio | It writes `0x0F` and `0x20` outright (the radio only read them back) and skips `0x27`. The slope threshold is `0x28`, not the radio's `0xFF`: by the register map a lower value trips on a smaller movement | live |
| Motion | Once a second, read `0x09` (interrupt status). Not zero = motion since the last read | live |
| Clear | When `0x09` is not zero, write `0x21`=`87`. The interrupt is latched, so it has to be cleared before the next motion can show | live |

Result, 12/11: the "Tamper" binary sensor in Home Assistant followed the board being moved across 15 motion
events.

**Limit: only chip id `0x23` is accepted.** That is what this unit reads. The preliminary STK8321 datasheet (v0.9.1)
gives `0x21`. No part that reads `0x21` is known to us, so the check stays as it is. On such a part the log would warn
"answered with chip id 0x21 (expected 0x23)", "Tamper" would never work and "Sensor fault" would stay on. If you see
that warning, please open an issue with the id it shows.

**Limit: a power loss that repeats every few seconds.** The set-up runs again each time, but motion that falls between
the power loss and the new set-up is missed, and no fault shows because the chip answers in between. Seen against the
simulated bus with a power loss every 3 s, not on a unit.

Not verified: which bit of `0x09` is the slope interrupt (any set bit counts), the acceleration data registers,
and how sensitive `0xFF` and `0x28` are in g.

## 3. `0x40`: Sensylink CHT8315 (temperature and humidity)

Register `0xFE` reads `0x5959` (Sensylink's maker id) and `0xFF` reads `0x8315` (measured). The chip sits at the
end of the small flex ribbon behind the vent grille, plugged into `J4` (photo).

### Registers seen

All values are 16 bits, high byte first.

| Register | Seen | Meaning | Evidence |
|---|---|---|---|
| `0x00` | `0x17A0` | temperature | measured + live |
| `0x01` | `0x4BE9` | humidity | measured + live |
| `0x02` | `0x0000` | not decoded | measured |
| `0x03` | reads `0x0880`; the radio then writes `0x0821` | configuration. Bits not decoded | measured |
| `0x04` | `0x0400` | not decoded | measured |
| `0x05` | radio writes `0x7F00` | not decoded. In the temperature format it would be 127 °C, a high limit that never trips | derived |
| `0x06` | radio writes `0x0480` | in the temperature format, 4.5 °C: the cloud's freeze threshold (doc 02 section 6) | derived |
| `0x07`, `0x08` | radio writes `0x5F00`, `0x0000` | not decoded | measured |
| `0xFE`, `0xFF` | `0x5959`, `0x8315` | maker id, part id | measured + live |

### Formulas

```text
temperature (°C) = (signed 16-bit raw >> 3) x 0.03125
humidity (%RH)   = raw / 32768 x 100, or 100 when the top bit is set (raw >= 0x8000)
```

Worked from the capture: `0x17A0` >> 3 = 756, x 0.03125 = 23.6 °C (74.5 °F). `0x4BE9` = 19433, / 32768 = 59.3 %RH.

The top bit of the humidity value is taken as "at full scale". Until this was added the bit was dropped, so a raw
`0x8000` would have shown as 0 %. Neither has been seen on the unit.

The raw temperature is treated as signed before the shift, so a reading below 0 °C comes out negative. That
path has not been tested: the bench never went below room temperature.

### What the takeover does

It reads the two ids, writes the radio's own `0x0821` to register `0x03`, then reads `0x00` and `0x01`. Whether
the chip would keep converting without that write was not tested. The published config goes on to the readings
only when the ids read `0x5959` and `0x8315` and the write is acknowledged (added after the soldered build, not
run on a unit).

Result, 12/11: hundreds of readings into Home Assistant, 22.6 to 23.7 °C (72.7 to 74.6 °F) and 41.7 to 53.3 %RH.
**These are values the stock firmware never reports** (doc 02 section 3).

Not done: a cross-check against a reference thermometer and hygrometer. The readings are plausible, not
calibrated.

## 4. The water rope

The rope is not on the bus. It is an analog voltage on one solder tab of the 3.5 mm jack `J1`.

### Which tab

`J1` has six solder tabs. With the jack opening on the left (`../photos/closeup-j1-s1-q2.jpg`), call the three
along the top a, b, c and the ones along the bottom d and f. (The point first lettered "e" turned out to be the
button's 3.3 V terminal, not a jack tab.) **Pad f is the bottom tab between the button `S1` and the board's mounting screw.**

Meter, 12/10, cell in, rope plugged in, radio asleep:

| Tab | Braid damp, out of water | Rope tip in water |
|---|---|---|
| a | 3.05 V | 2.28 to 2.33 V |
| b, c, d | 0.00 V | 0.00 V |
| f | 0.91 V | 1.64 to 1.66 V |

Water between the rope's two conductors pulls tab a down and tab f up by about the same amount (0.75 V each
way). So the wet braid acts as a resistor between a line fed from the 3.3 V rail and the sense line (derived).
Tab f is the one to read: it rises with water and rests near ground when the rope is dry. What holds it low
was not traced: with the rope unplugged, pad f is open.

### Calibration with the radio held in reset

This is the takeover's operating condition: Pad 3 grounded, ESP32 ADC (GPIO34, 12 dB attenuation) through a
1 kOhm series resistor to pad f, 12/11. Two rows are carried over from the 12/10 meter table above (radio
asleep, not in reset) and are marked; they were not repeated in reset.

| Rope state | Voltage at pad f | "Water" |
|---|---|---|
| Unplugged | Open circuit. The input floats and picks up 60 Hz mains hum on an unshielded jumper. Not a usable level | undefined |
| Plug half way in | The plug bridges jack contacts and drags the 3.3 V rail down to about 1.72 V. Both I2C chips drop off the bus until the plug is fully in or out | fault |
| Bone dry, fully seated (dry for 24 h or more) | 0.142 to 0.296 V, average 0.181 V | off |
| Braid still damp from earlier dips | about 0.91 V (meter, 12/10, radio asleep) | off |
| Tip dipped in water | 1.64 to 1.66 V (meter, 12/10, radio asleep) | on |
| A length of rope under water in a cup | climbs over about 3 s (0.95, 2.37, 3.155 V), then flat at 3.155 V for 17 of 17 samples | on |
| Lifted out again | falls back below 0.80 V | off |

Two limits of the ESP32's ADC shape the ends of that table. Its floor at this setting is about 0.14 V (it read
0.142 V with nothing connected on an earlier run), so "bone dry" is at or near zero. Its ceiling is about
3.16 V, so "under water" is at or near the 3.3 V rail.

### Thresholds

| Setting | Value | Margin |
|---|---|---|
| Wet at or above | 1.05 V | 0.21 V under the lowest wet reading (1.26 V, soldered build, 12/17/2026) |
| Dry below | 0.95 V | 0.04 V over the highest dry reading (0.91 V, damp braid) |
| Clear delay | 2 s, applied first | the level must stay dry for 2 s before it counts as dry. A shorter dry gap is bridged |
| Wet delay | 5 s, applied second | the level, with short gaps bridged, must stay wet for 5 s before "Water" turns on (added after the soldered build, not run on a unit) |

Until 12/17/2026 these were 1.30 and 1.15 V. A rope in a cup of water on the soldered build read only 1.26 to
1.41 V, so a small leak could have gone unseen. The cost is that a braid still damp from a leak may take longer
to clear.

The band between 0.95 and 1.05 V holds the last state. The clear delay is there because water takes about three
seconds to climb the braid, and a level crossing the band slowly must not flip the sensor back and forth. The
wet delay is there for the soldered build, where a dry rope showed single half-second spikes to about 1.1 V
(doc 04 section 4); it also means a leak shows 5 s later. The ESPHome config takes 20 samples a second and
compares the peak of the last half second, four times a second.

**The order of the two delays is a trade-off.** The clear delay comes first, so a leak whose reading dips below the
threshold for a moment neither turns "Water" off nor starts the 5 s again. With the wet delay first, one dip of 0.75 s
turned "Water" off during a leak (0.5 s was enough in one run of five, depending on where it fell in the half-second
peak), and a 0.75 s dip every 4 s kept it off for as long as the dips went on. The cost of this order is on a dry rope: the 2 s hold counts towards the 5 s.

| Dry rope with | "Water" |
|---|---|
| one spike of 0.1 or 0.5 s | stays off |
| one wet burst of 2.45 s or less | stays off |
| one wet burst of 2.5 or 2.55 s | turns on for a moment in some runs |
| one wet burst of 2.6 s or more | turns on, at 2.6 s only for a moment |
| 0.1 s spikes, one every 2.35 s or less | turns on after 5 s and stays on while they last |
| 0.1 s spikes, one every 2.5 s | turned on in 8 of 10 one-minute runs, 13 s after the first spike at the earliest, and off again in some |
| 0.1 s spikes, one every 2.75 s or more | stays off |
| 0.5 s spikes, one every 2.5 s / 3 s / 3.5 s | turns on and stays on / turns on now and then / stays off |

These are from ESPHome's own filter code (2026.10.0) run on a computer with made-up voltages, not from the unit. Dips
in a wet reading have not been seen on the unit, and only single spikes have been seen on a dry rope. For a leak alarm a
false alert was judged better than a missed leak.

A damp braid is the case to watch. A rope that had been wet read about 0.9 V while drying and 0.18 V a day
later. 0.9 V is close enough to the dry threshold that a rope lying somewhere damp may need its own numbers.
Both thresholds are substitutions in the config.

### Open on the rope

- "Rope unplugged" cannot be reported: the open input floats. A weak pull-down on the ESP32 side might pin it
  low. Not tried, and it could shift the levels above.
- With the rope unplugged, hum peaks may cross the wet threshold. Run with the rope seated.
- The underside floor contacts were not measured. Whether they share pad f is not known.
- Chained ropes and long runs were not tested.
- The pin the ESP32 reads with, GPIO34, is our choice for the DevKit. It has nothing to do with the
  `GPIO[34]` line in the stock radio's boot text (doc 01 section 4); which radio pin reads the rope is not traced.

## 5. Not on the bus

| Part | Where | Status |
|---|---|---|
| Push button | `S1` pad B, tied to 3.3 V while pressed | measured by meter, not yet read by the ESP32 |
| Status LED | Module Pad 4, active LOW | wake pattern logged, not yet driven by the ESP32 |
| Buzzer | `Q2` (`1AM`, NPN), base fed from module Pad 5 through capacitor `C12` | mapped by meter; no sound yet from the ESP32 (doc 04 section 6) |

## 6. What this adds up to

Everything the detector senses is reachable on five points without the radio: two I2C pads, one jack tab, reset
and ground. The 3.3 V rail, the pull-ups and both chips stay powered while the radio is held in reset (doc 01
section 6). Doc 04 puts an ESP32 on those five points.

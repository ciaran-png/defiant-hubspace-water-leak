# 01. Hardware teardown: the detector

Device: Defiant Wireless Battery-Operated Smart Water Leak Detector with a 4 ft sensing cable, "Powered by
Hubspace". Model `SWLZ20BWB` (Home Depot internet number 338277757). Bought at a Home Depot store in
December 2026.

Every line below carries its evidence level:

- **photo**: read directly off a photo in [`../photos/`](../photos/).
- **record**: read from the device's own cloud record, its label, its manual or its FCC filing.
- **measured**: read from the live board with a multimeter, a listen-only serial adapter, logger or sniffer.
- **live**: ran end to end on the board from an ESP32 with ESPHome and Home Assistant (doc 04).
- **derived**: a conclusion from the lines above it, not itself measured.
- **not known**: looked for and not settled.

## 1. Safety

The detector runs on 3 V lithium cells. There is no mains voltage and nothing in it can hurt you. What can be
hurt is the hardware:

- Move leads with the cell out. The pads are small and a slipped clip shorts neighbours.
- A second board wired to the pads must never sit unpowered while the cell is in: the detector's pull-ups would
  feed it through its pin protection diodes (doc 04 section 3).
- The rope's 3.5 mm plug shorts jack contacts while it is half way in and pulls the 3.3 V rail down to about
  1.72 V (measured, doc 03 section 4). Seat the plug fully before the cell goes in.
- The buzzer is rated 80 dB (record: retail listing). A wet rope on a stock unit sets it off, unless the alarm
  sound is set to silent in the app first (doc 02).

## 2. What is in the box

| Part | Finding | Evidence |
|---|---|---|
| Detector | Square light-grey housing. Underside label: "Smart Water Leak Detector", `IP54`, model `SWLZ20BWB`, `CR123A*2 3V`, "Contains FCC ID: 2AB2Q-LA02301", date code `0726`, made in Thailand | photo `enclosure-bottom-label.jpg` |
| Underside | Two round metal contacts, a keyhole slot for a screw, four feet. The manual describes floor contacts that detect water under the housing; these two are the only candidates. Not tested here: every test used the rope | photo + record, not tested |
| Battery cover | Twists off counterclockwise, by hand. No glue, no cutting | photo (label text) |
| Cells | Two CR123A, one bay on each side of the board, wired in parallel. One cell alone runs the detector, from either bay | measured |
| Sensing rope | 4 ft braided cable with a 3.5 mm plug. Water on the braid is a leak (measured at the tip and with a length under water). The listing says ropes can be chained; one rope was tested | measured (one rope) |
| Vent sensor | A small flex ribbon in the top cover, behind the vent grille, carrying the temperature and humidity chip. It plugs into the board at `J4` | photo `board-with-cht8315-ribbon.jpg` |

The QR code and the setup code on the label and on the radio module are painted over in every photo.

## 3. The board

One green PCB, silkscreen `P-SS-A10-01A-A`, `V2.0`, date code `2510` (photo). Photos: `board-top.jpg`,
`board-bottom.jpg`, `closeup-module-pads.jpg`, `closeup-j1-s1-q2.jpg`.

### Top side

| Ref | Part | Finding | Evidence |
|---|---|---|---|
| (module) | Radio module | Leedarson `LA02301`: castellated module on a black PCB, metal shield stamped `2920`, antenna connector at one corner. One edge carries a row of 9 gold pads with printed names (section 5) | photo + record (FCC ID on the label) |
| (module) | Chip | **ESP32-U4WDH**, chip revision 3, 4 MB flash, running Afero's radio firmware. The part name is from the module's FCC filing; revision and flash size are from its own boot text (section 4) | record + measured |
| (module) | Lock state | **Flash encryption is enabled**; the boot text reports "0 plaintext flashes left". The stored firmware cannot be read in clear and a plain image will not run on this chip. That blocks reflashing the radio. It does not block replacing it (doc 04) | measured |
| `J1` | Rope jack | 3.5 mm jack, six solder tabs. The rope's sense voltage is on one of them, "pad f" (doc 03 section 4) | photo + measured |
| `S1` | Push button | Tactile switch beside the jack. One terminal sits on 3.3 V; the other, "pad B", goes to 3.3 V while pressed (section 5) | measured |
| `LED1` | Status LED | One package, more than one colour: the bench saw it blink green and blink red | photo + measured |
| `H1` | Buzzer | Round black sounder in the middle of the board | photo |
| `Q2` | Buzzer transistor | SOT-23 marked `1AM` (an MMBT3904, NPN). Leg 1 reads 0 ohm to the battery minus tab (the emitter, at ground). Leg 2 = base and Leg 3 = collector follow from the SOT-23 pinout | photo + measured (Leg 1) + derived (Legs 2, 3) |
| `J4` | Ribbon connector | Flex connector for the vent sensor ribbon. With the ribbon unplugged the temperature and humidity chip never answers (doc 03) | photo + measured |
| (small IC) | Leadless chip between `J4` and the buzzer | Most likely the accelerometer: it is the only I2C chip left once the ribbon is unplugged. Marking not read | derived |
| Test pads | Round pads `FAC`, `T3`, `3V3`, `RX2` | `3V3` is the main 3.3 V rail (3.33 V). `T3` appears to sit on module Pad 4's trace (photo reading, not checked by continuity). `RX2` idles at 3.3 V and gave no bytes in one 115200 baud listen | photo + measured |

### Bottom side

| Ref | Part | Finding | Evidence |
|---|---|---|---|
| `P1`, `P2` | Battery plus contacts | Silkscreen `VBAT1` and `VBAT2`, one for each bay. The minus contacts are the two spring tabs at the other end. The battery minus tab is the ground used for every measurement here | photo + measured |
| `U2`, `L1` | Supply | A small converter IC with an inductor, between the battery contacts. It makes the 3.3 V rail. Type and marking not read | photo + derived |
| `U6`, `Q1`, `Q3` to `Q5`, `D6` to `D9` | Small parts | Not traced | photo, not known |
| `P3`/`T1`, `P4`/`T2` | Two gold spring contacts | They line up with the two metal floor contacts in the housing | photo + derived |
| Factory pads | Seven round pads in two rows: `RST1`, `GND1`, `3V3` and `EN1`, `FAC1`, `RX1`, `TX1` | `TX1` carries the radio's boot text (section 4). The others were not used: the takeover reaches reset on the module's own pad row instead | photo + measured (`TX1`) |

### Looked for and not seen

- A second microcontroller. An early working model had one under the buzzer, fed by a serial line. It is
  withdrawn: the two module pads thought to be that serial line decode as I2C, and only two chips ever answer on
  the bus (doc 03). The radio module runs all the logic (derived).

## 4. The radio's boot text (115200 baud 8N1, listen only)

Two wires: a 3.3 V USB serial adapter's ground on the battery minus tab and its receive pin on module Pad 8.
The same text appears on the bottom-side pad `TX1`. Nothing was connected to the adapter's transmit pin. The
detector ran from its own cell. The raw capture prints the unit's ids and radio addresses in clear, so it is not
published; these are the facts read from it:

| Item | Value |
|---|---|
| Chip | ESP32, revision 3, 4 MB flash |
| Project name | `leak_sensor_release_gke-thd_afl`. The field holds 31 characters and this fills it, so the name is cut off (derived); on the sister strip the same pattern ends in `_aflib` |
| Afero firmware | 2.6.1.32 |
| ESP-IDF build | `118b942c` |
| Flash encryption | enabled, 0 plaintext flashes left |
| Pins set up through the GPIO driver | one line only: `GPIO[34] InputEn: 1 Pullup: 1` |
| Serial drivers | two UART drivers installed |
| Sleep | light sleep enabled; every GPIO is isolated in sleep |

The last row matters at the bench: while the radio sleeps its pins float, so a voltage read on a module pad
during sleep says little about what the radio does with it.

## 5. Pin map

Numbering. The 9-pad row is the line of gold pads on the module, Pad 1 at the end printed `GND`
(`closeup-module-pads.jpg`). The module has more castellations on its two long edges; the bench called them T1 to
T7 and B1 to B6, left to right.

**This is not the pad order of the sister project.** The radio module in the EcoSmart strip numbers its row
differently (reset is its Pad 2). Do not carry a pad number from one board to the other.

### The pads the takeover uses

| Signal | Where | Evidence | Confidence |
|---|---|---|---|
| Radio reset | Pad 3 (`RST`) | Jumpered to the battery minus tab with the cell in: `LED1` stays dark, no boot pattern, and the 3.3 V rail holds at 3.33 V | measured + live |
| I2C data (SDA) | Pad 6 | Clean decodes with a listen-only sniffer, then driven by the ESP32 | measured + live |
| I2C clock (SCL) | Pad 7 | Same. Both pads keep their on-board 4.69 kOhm pull-ups to 3.3 V with the radio in reset | measured + live |
| Rope sense voltage | `J1` pad f | Meter with the radio asleep, then the ESP32's ADC with the radio in reset (doc 03 section 4) | measured + live |
| Ground | Battery minus tab | `Q2` Leg 1 reads 0 ohm to it | measured |
| Button | `S1` pad B | Cell out, meter from the round `3V3` pad: pad A 0 ohm always, pad B open when released and 0 ohm when held. So pad B goes to 3.3 V while pressed (active HIGH). Not yet read through the ESP32 | measured, not live |
| Status LED | Pad 4 | Logger: the same wake pattern at cell insertion and at rope plug-in (a 10 Hz flicker, then an exact 2 Hz blink, 250 ms on and off). Active LOW fits the pattern; the polarity was not metered. Which colour it drives is not known. Not yet driven from the ESP32 | measured, not live |
| Buzzer drive | Pad 5, then `Q2` | Cell out, meter between `Q2`'s base and Pad 5: the reading climbs steadily and never settles, which is a capacitor in series (`C12`). So Pad 5 can only pass a tone to `Q2`, never a steady level. Driving `Q2`'s base from the ESP32 made no sound in two tries with held probes (doc 04 section 6) | measured, open |

### Other pads

| Pad | Reading | Status |
|---|---|---|
| Pad 8 | The radio's boot text at 115200 baud (UART0 transmit) | measured |
| Pad 1 | Printed `GND`. Not metered | photo |
| Pad 2, Pad 9 | Read as `FAC` and `RX0` from the printed names. Not metered | photo |
| B4 (bottom edge, 4th from left) | 0 V asleep. After a wake: about 1.5 V, then a 0 to 3.3 V square wave whose average falls from 1.11 to 0.75 V, then steady high. Touching it with the meter while the LED blinked red turned the LED green. Looks like a second LED channel | measured, function not known |
| Round `T3` | Shows the same 2 Hz blink as Pad 4 | measured, derived: same net |
| T1, T2, T4, T5, B2 | Steady 3.3 V, rope dry and wet, radio asleep | not known |
| T6, T7, B3, B5, B6 | 0 V, rope dry and wet, radio asleep | not known |
| Edge T3, B1 | Float | not known |

Two earlier calls are withdrawn and are listed so nobody repeats them: "B4 is the water line" and "round `T3` is
the button". Both pads behave like LED channels. The water line is `J1` pad f and the button is `S1` pad B.

## 6. Power

| Check | Result | Evidence |
|---|---|---|
| Round `3V3` pad, radio running | 3.29 to 3.30 V at wake, then 3.33 V steady | measured |
| Round `3V3` pad, radio held in reset | 3.33 V at once and steady (3.165 V on an ESP32 ADC at 12 dB, which is that ADC's full scale) | measured |
| Pads 6 and 7, radio held in reset | 4.69 kOhm to the 3.3 V rail on each | measured |
| Both bays | Either bay runs the board | measured |

So the 3.3 V rail, the I2C pull-ups and both sensor chips stay powered while the radio is held in reset. That is
what makes the takeover in doc 04 possible without adding a supply.

## 7. Still not known

| Item | What would settle it |
|---|---|
| Which pad drives which LED colour, and the LED polarity | Sink Pad 4, then B4, through 1 kOhm with the radio in reset |
| The buzzer's tone and why the base drive was silent | A soldered lead on `Q2` Leg 2 and a frequency sweep; or a logger on Pad 5 during a stock alarm |
| Pad 1 (`GND`), Pad 2, Pad 9, round `RX2`, the edge pads | Continuity with the cell out |
| What the floor contacts read | The same voltage test as the rope, on `P3`/`P4` |
| The supply IC and whether the detector can power an ESP32 as well | Marking, and a current measurement. Not tried: the bench ESP32 ran from USB |

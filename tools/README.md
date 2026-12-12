# tools/

Three small listen-only capture scripts used for the findings in `../docs/`. They need Python 3.9+ and
`pyserial`. None of them writes a byte to the serial port, and none stores a path, a port name or a device id:
the port comes from `--port` or from the `SERIAL_PORT` environment variable (a shell pattern such as
`/dev/cu.usbmodem*` works).

| Script | Use |
|---|---|
| `i2c_listen.py` | Logs a listen-only I2C sniffer (a second ESP32 on module Pads 6 and 7) with wall-clock timestamps. This is how the two sensor chips and the radio's set-up writes were read (doc 03) |
| `swlz_uart_listen.py` | Quick look at one pad through a USB serial adapter: hex and text on screen. This is how the radio's boot log was found on Pad 8 and on the bottom pad `TX1` (doc 01) |
| `swlz_capture.py` | Long capture of the same line: groups bytes into bursts, writes a `.log` and a `.jsonl`, takes baud changes and text marks from two control files while it runs |

```bash
pip install pyserial
python3 tools/swlz_uart_listen.py --port /dev/cu.usbmodemXXXX --baud 115200 --seconds 120
python3 tools/swlz_capture.py     --port /dev/cu.usbmodemXXXX --minutes 30 --out ../swlz-captures
python3 tools/i2c_listen.py       --port /dev/cu.usbserial-XXXX --minutes 60 --out ../swlz-captures
```

## The I2C sniffer that `i2c_listen.py` reads

`i2c_listen.py` is only the logger. The sniffer itself was a spare ESP32 DevKit running an 85-line Arduino
sketch (not in this package): GPIO21 and GPIO22 as plain inputs with no pull-ups, an interrupt on each line,
one text line per transaction at 921600 baud. Any sniffer that prints lines works. The format it printed:

```text
<ms since boot> S 1E+ 00+ S 1F+ 23- P
```

`S` is a START, `P` a STOP, each byte is followed by `+` (ACK) or `-` (NACK). The first byte after a START is
the address byte: `1E`/`1F` are write/read for 7-bit address `0x0F`, `80`/`81` for `0x40`.

Sniffer wiring: its ground to the battery minus tab, one input on Pad 6 (SDA), one on Pad 7 (SCL). A 1 kOhm
resistor in series with each input is a cheap guard while listening. It comes out again for the takeover,
where the ESP32 drives the bus (doc 04).

## What was tried and did not work

- A Flipper Zero as the I2C sniffer (its I2C Tools app) showed nothing on this bus. The ESP32 sniffer decoded it
  cleanly.
- Reading Pad 7 as a UART gave one stray byte a second and, during an alarm, a stream of `0xF0` at 921600 baud.
  That was the I2C clock (about 94 kHz) seen through a serial port, not serial data. It is what pointed to I2C.

## Privacy

The radio's boot log prints the unit's ids and radio addresses in clear, so a UART capture is private data.
Write captures to a folder outside this package (`--out`). The default folder name `captures/` is ignored by
git, and `../scripts/audit_no_secrets.py` fails on any `.log` or `.jsonl` file inside the package.

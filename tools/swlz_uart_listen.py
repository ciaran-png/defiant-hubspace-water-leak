#!/usr/bin/env python3
"""swlz_uart_listen.py: quick listen-only UART look at one pad of the SWLZ20BWB, printed to the screen.

For a USB serial adapter or a Flipper Zero in GPIO > USB-UART Bridge mode. Never writes to the port.
Every chunk is printed as hex and as a Python bytes literal, so binary data survives next to boot text.

    swlz_uart_listen.py --port /dev/cu.usbmodemXXXX [--baud 115200] [--seconds 600]

The port can also come from the SERIAL_PORT environment variable; a shell-style pattern is accepted.

Wiring (docs/01-HARDWARE-TEARDOWN.md): adapter GND to the battery minus tab, adapter RX to the pad under
test. The radio's boot log is on module Pad 8 and on the bottom-side pad TX1, 115200 8N1. Nothing goes on
the adapter's TX pin. The detector runs from its own CR123A cell.

The boot log prints the unit's ids and radio addresses in clear. Redact before you share a line of it.
"""
import argparse
import datetime as dt
import glob
import os
import sys
import time

import serial  # pyserial


def find_port(pattern):
    if not pattern:
        sys.exit("no serial port: pass --port or set SERIAL_PORT")
    hits = sorted(glob.glob(pattern))
    if not hits:
        sys.exit(f"no serial port matches {pattern}")
    return hits[0]


ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("--port", default=os.environ.get("SERIAL_PORT"), help="serial device of the adapter (or SERIAL_PORT)")
ap.add_argument("--baud", type=int, default=115200)
ap.add_argument("--seconds", type=int, default=600)
a = ap.parse_args()

port = find_port(a.port)
print(f"[{dt.datetime.now():%H:%M:%S}] {port} @ {a.baud} 8N1 ({a.seconds}s, listen-only)...", flush=True)
with serial.Serial(port, a.baud, timeout=0.08) as ser:
    start = time.time()
    while time.time() - start < a.seconds:
        chunk = ser.read(512)
        if chunk:
            ts = dt.datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{ts}] ({len(chunk):3d}B) {chunk.hex(' ')} | {chunk!r}", flush=True)

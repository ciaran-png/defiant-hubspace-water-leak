#!/usr/bin/env python3
"""i2c_listen.py: log a listen-only I2C sniffer's serial output, one timestamped line per transaction.

The sniffer is a second ESP32 whose two inputs sit on the detector's SDA (module Pad 6) and SCL (Pad 7)
with its ground on the battery minus tab. It never drives the bus. It prints one text line per transaction
at 921600 baud:

    <ms since boot> S <byte><+|-> <byte><+|-> ... P        S = START, P = STOP, + = ACK, - = NACK

This script only reads the serial port. Each line is stamped with the wall-clock time, written to
<out>/i2c-<stamp>.log and echoed to the screen.

    i2c_listen.py --port /dev/cu.usbserial-XXXX [--minutes 60] [--baud 921600] [--out captures]

The port can also come from the SERIAL_PORT environment variable; a shell-style pattern is accepted.
A capture can hold nothing private (the bus carries sensor registers only), but keep the folder out of the
package anyway: the audit script rejects .log files.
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
ap.add_argument("--port", default=os.environ.get("SERIAL_PORT"), help="serial device of the sniffer (or SERIAL_PORT)")
ap.add_argument("--baud", type=int, default=921600)
ap.add_argument("--minutes", type=float, default=60)
ap.add_argument("--out", default="captures", help="folder for the log (created if missing)")
a = ap.parse_args()

port = find_port(a.port)
os.makedirs(a.out, exist_ok=True)
path = os.path.join(a.out, f"i2c-{dt.datetime.now():%Y%m%d-%H%M%S}.log")
log = open(path, "a", buffering=1)
s = serial.Serial(port, a.baud, timeout=0.2)
end = time.time() + a.minutes * 60
print(f"[{dt.datetime.now():%H:%M:%S}] listening {port} @{a.baud} -> {path}", flush=True)
buf = b""
while time.time() < end:
    buf += s.read(4096)
    while b"\n" in buf:
        raw, buf = buf.split(b"\n", 1)
        line = raw.decode("latin1").rstrip("\r")
        if not line:
            continue
        out = f"[{dt.datetime.now():%H:%M:%S.%f}"[:-3] + f"] {line}"
        log.write(out + "\n")
        print(out, flush=True)

#!/usr/bin/env python3
"""swlz_capture.py: continuous listen-only UART capture for the SWLZ20BWB bench, with bursts and marks.

Reads a USB serial adapter (or a Flipper Zero in GPIO > USB-UART Bridge mode) and never writes to it.
Bytes closer together than GAP seconds form one burst; each burst is logged with a timestamp, hex and
printable text (<out>/uart-<stamp>.log), and also written as one JSON line (<out>/uart-<stamp>.jsonl)
for decoding.

    swlz_capture.py --port /dev/cu.usbmodemXXXX [--baud 115200] [--minutes 30] [--out captures]

The port can also come from the SERIAL_PORT environment variable; a shell-style pattern is accepted.

Control files (written by whoever drives the bench, read and deleted here):
  <out>/.baud  e.g. "460800": reopen the port at that rate. On a Flipper it only takes effect on the wire
               if the USB-UART Bridge config has Baudrate = Host; a fixed rate there wins.
  <out>/.mark  any text: logged once as a MARK line (e.g. "pass 1: probe on Pad 7").

Raw captures carry the unit's ids and radio addresses (the boot log prints them in clear). Keep the output
folder out of anything you publish: the audit script rejects .log and .jsonl files.
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys
import time

import serial  # pyserial

GAP = 0.02          # seconds of silence that closes a burst
SHOW = 96           # bytes of each burst echoed to stdout (the log keeps all of it)
HEARTBEAT = 120     # seconds between "alive" lines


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
ap.add_argument("--minutes", type=float, default=30)
ap.add_argument("--out", default="captures", help="folder for the logs and control files (created if missing)")
a = ap.parse_args()

PORT = find_port(a.port)
CAP = a.out
os.makedirs(CAP, exist_ok=True)
baud = a.baud
minutes = a.minutes
stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
logf = open(os.path.join(CAP, f"uart-{stamp}.log"), "a", buffering=1)
jsonf = open(os.path.join(CAP, f"uart-{stamp}.jsonl"), "a", buffering=1)


def now():
    return dt.datetime.now().strftime("%H:%M:%S.%f")[:-3]


def out(line, echo=True):
    if echo:
        print(line, flush=True)
    logf.write(line + "\n")


def control(name):
    p = os.path.join(CAP, name)
    if os.path.exists(p):
        with open(p) as fh:
            v = fh.read().strip()
        os.remove(p)
        return v
    return None


def printable(b):
    return "".join(chr(c) if 32 <= c < 127 else "." for c in b)


def open_port(rate):
    return serial.Serial(PORT, rate, timeout=0.005)


burst, b_start, last, total, bursts = bytearray(), 0.0, 0.0, 0, 0


def flush():
    global burst, bursts
    if not burst:
        return
    bursts += 1
    ts = dt.datetime.fromtimestamp(b_start).strftime("%H:%M:%S.%f")[:-3]
    full = f"[{ts}] ({len(burst)}B @{baud}) {burst.hex(' ')} | {printable(burst)}"
    logf.write(full + "\n")
    shown = burst[:SHOW]
    more = f" ... +{len(burst) - SHOW}B" if len(burst) > SHOW else ""
    print(f"[{ts}] ({len(burst)}B @{baud}) {shown.hex(' ')}{more} | {printable(shown)}", flush=True)
    jsonf.write(json.dumps({"t": round(b_start, 4), "baud": baud, "n": len(burst), "hex": burst.hex()}) + "\n")
    burst = bytearray()


ser = open_port(baud)
out(f"[{now()}] START {PORT} @ {baud} 8N1, listen-only, {minutes:g} min -> {os.path.basename(logf.name)}")
end = time.time() + minutes * 60
hb = time.time()
while time.time() < end:
    new = control(".baud")
    if new:
        flush()
        ser.close()
        baud = int(new)
        ser = open_port(baud)
        out(f"[{now()}] BAUD -> {baud}")
    mark = control(".mark")
    if mark:
        flush()
        out(f"[{now()}] MARK {mark}")
    try:
        chunk = ser.read(4096)
    except (serial.SerialException, OSError) as e:
        flush()
        out(f"[{now()}] PORT ERROR {e}; reopening in 1 s")
        time.sleep(1)
        try:
            ser.close()
        except Exception:
            pass
        try:
            ser = open_port(baud)
        except Exception as e2:
            out(f"[{now()}] reopen failed: {e2}")
        continue
    t = time.time()
    if chunk:
        if burst and t - last > GAP:
            flush()
        if not burst:
            b_start = t
        burst += chunk
        last = t
        total += len(chunk)
    elif burst and t - last > GAP:
        flush()
    if t - hb > HEARTBEAT:
        out(f"[{now()}] alive: {total} bytes in {bursts} bursts @ {baud}")
        hb = t
flush()
out(f"[{now()}] END {total} bytes in {bursts} bursts")

#!/usr/bin/env python3
"""Pre-publish privacy and secret audit for the Defiant Hubspace SWLZ20BWB water leak detector package.

Fails (exit code 1) if ANY file in this directory contains:
  1. Raw firmware / certificate / capture / slicer-bundle file types (.bin, .elf, .pem, .key, .crt, .log,
     .jsonl, .3mf, .gcode), a file with "secret" in its name, or an ESPHome build folder (.esphome/)
  2. JPEG EXIF / XMP / IPTC / COM metadata segments or PNG text/EXIF/timestamp chunks
  3. Local filesystem home paths (/Users/<name>, /home/<name>, C:\\Users\\<name>)
  4. Real MAC addresses (colon or hyphen form, or 12 bare hex digits), Afero device ids (16 bare hex
     digits), 24-character Hubspace setup codes (grouped or bare), latitude/longitude pairs, PEM headers,
     private LAN IPv4 addresses (192.168/16, 10/8, 172.16/12), Tailscale / carrier-grade NAT addresses
     (100.x.x.x), or any value listed in your own private-values file (see PRIVATE_VALUES below; never
     stored here).

Not caught by the generic patterns: UUIDs. The device dump inside library/water-leak-sensor.patch carries
random UUIDs written by aioafero's anonymizer in place of the real ids, network name and radio addresses.
Only a private-values file can tell a random UUID from a real one, so run with --private-values before
publishing.
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_SUFFIXES = {
    ".bin", ".elf", ".hex", ".pem", ".crt", ".key", ".der", ".p12", ".pfx", ".3mf", ".gcode",
    ".log", ".jsonl", ".ndjson",
}

# Folders that must never sit inside the package: ESPHome writes its build output and a copy of the
# resolved config (Wi-Fi credentials included) into .esphome/.
FORBIDDEN_DIRS = {".esphome"}

TEXT_PATTERNS = [
    ("Local user home path", re.compile(r"(/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+|C:\\+Users\\+[A-Za-z0-9._-]+)")),
    ("PEM certificate or private key", re.compile(r"-----BEGIN [A-Z0-9 ]+-----")),
    ("Hardware MAC address", re.compile(r"\b(?!00:00:00:00:00:00)(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}\b", re.I)),
    # 12 bare hex digits with at least one letter and one digit, not part of a UUID or a longer hex run
    ("Hardware MAC address (12 bare hex)", re.compile(
        r"(?<![0-9a-f-])(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{12}(?![0-9a-f-])", re.I)),
    ("Afero device id (16 bare hex)", re.compile(r"(?<![0-9a-f-])[0-9a-f]{16}(?![0-9a-f-])", re.I)),
    ("Hubspace setup code (24 hex in groups of 4)", re.compile(r"\b(?:[0-9A-F]{4}[ \u2014-]+){5}[0-9A-F]{4}\b")),
    ("Hubspace setup code (24 bare hex)", re.compile(r"(?<![0-9a-f])[0-9a-f]{24}(?![0-9a-f])", re.I)),
    ("Latitude/longitude pair", re.compile(r"[-+]?\d{1,2}\.\d{4,}\s*,\s*[-+]?\d{1,3}\.\d{4,}")),
    ("geo-coordinates value", re.compile(r"geo-coordinates\"?\s*[:,][^\n]{0,80}\d{1,3}\.\d{3,}")),
    ("Private LAN IPv4 address", re.compile(
        r"\b(?:192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b")),
    # 100.64.0.0/10 is the range Tailscale hands out. Every 100.x.x.x address is blocked: none belongs here.
    ("Tailscale / CGNAT IPv4 address", re.compile(r"\b100\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")),
    ("Internal path reference", re.compile(r"(~/hq\b|~/mcp-home\b|homeassistant\.local)", re.I)),
]

# Your own private values (addresses, ids, setup code, coordinates, network name, names) are NOT stored in
# this script, not even hashed: short values are trivial to brute-force from a hash. Keep them in a file
# outside anything you publish, one value per line, and pass it with --private-values or AUDIT_PRIVATE_VALUES.
PRIVATE_VALUES: set[str] = set()

PNG_FORBIDDEN_CHUNKS = {b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"}


def check_jpeg_clean(path: Path) -> list[str]:
    data = path.read_bytes()
    if not data.startswith(b"\xff\xd8"):
        return [f"{path.relative_to(ROOT)}: invalid JPEG header"]
    issues = []
    i = 2
    while i + 4 <= len(data) and data[i] == 0xFF:
        marker = data[i + 1]
        if marker in (0xD9, 0xDA):  # EOI or SOS (scan data starts)
            break
        if marker in (0xD8, 0x01) or (0xD0 <= marker <= 0xD7):
            i += 2
            continue
        seg_len = struct.unpack(">H", data[i + 2 : i + 4])[0]
        payload = data[i + 4 : i + 2 + seg_len]
        if marker == 0xE1 and (payload.startswith(b"Exif") or b"ns.adobe.com" in payload):
            issues.append(f"{path.relative_to(ROOT)}: contains JPEG APP1 EXIF/XMP metadata")
        elif marker == 0xED:
            issues.append(f"{path.relative_to(ROOT)}: contains JPEG APP13 IPTC metadata")
        elif marker == 0xFE:
            issues.append(f"{path.relative_to(ROOT)}: contains JPEG COM comment segment")
        i += 2 + seg_len
    return issues


def check_png_clean(path: Path) -> list[str]:
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return [f"{path.relative_to(ROOT)}: invalid PNG header"]
    issues = []
    i = 8
    while i + 8 <= len(data):
        length = struct.unpack(">I", data[i : i + 4])[0]
        ctype = data[i + 4 : i + 8]
        if ctype in PNG_FORBIDDEN_CHUNKS:
            issues.append(f"{path.relative_to(ROOT)}: contains PNG {ctype.decode('ascii')} metadata chunk")
        i += 12 + length
        if ctype == b"IEND":
            break
    return issues


def check_stl_header(path: Path) -> list[str]:
    data = path.read_bytes()
    hdr = data[:80].decode("ascii", errors="ignore")
    issues = []
    for label, pat in TEXT_PATTERNS:
        if pat.search(hdr):
            issues.append(f"{path.relative_to(ROOT)}: binary STL header matched {label}")
    return issues


def check_text_file(path: Path) -> list[str]:
    issues = []
    text = path.read_text(encoding="utf-8", errors="replace")
    for lineno, line in enumerate(text.splitlines(), start=1):
        for label, pat in TEXT_PATTERNS:
            m = pat.search(line)
            if m:
                issues.append(f"{path.relative_to(ROOT)}:{lineno}: {label} -> '{m.group(0)}'")
        low_line = line.lower()
        for tok in re.findall(r"[a-z0-9_.@:-]{4,}", low_line):
            if tok in PRIVATE_VALUES or tok.strip(".-_:") in PRIVATE_VALUES:
                issues.append(f"{path.relative_to(ROOT)}:{lineno}: matched one of your private values")
        # ids and addresses hidden inside a longer run (for example a Bluetooth advert payload)
        for value in PRIVATE_VALUES:
            if len(value) >= 12 and value in low_line:
                issues.append(f"{path.relative_to(ROOT)}:{lineno}: a private value appears inside a longer string")
                break
    return issues


def main() -> int:
    failures: list[str] = []
    checked = 0

    import argparse
    import os

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--private-values", default=os.environ.get("AUDIT_PRIVATE_VALUES"),
                    help="file kept OUTSIDE the package, one private value per line")
    args = ap.parse_args()
    if args.private_values:
        pv = Path(args.private_values).expanduser()
        if ROOT in pv.resolve().parents:
            print("the private-values file must live outside the package", file=sys.stderr)
            return 2
        PRIVATE_VALUES.update(v.strip().lower() for v in pv.read_text().splitlines() if len(v.strip()) >= 4)
    else:
        print("note: no --private-values file given; only the generic patterns are checked", file=sys.stderr)

    flagged_dirs: set[str] = set()
    for p in sorted(ROOT.rglob("*")):
        if p.is_dir() or p.name == ".DS_Store" or "__pycache__" in p.parts or ".git" in p.parts:
            continue
        bad_dirs = FORBIDDEN_DIRS.intersection(p.relative_to(ROOT).parts)
        if bad_dirs:
            for d in sorted(bad_dirs - flagged_dirs):
                failures.append(f"{d}/: forbidden folder inside the package (build output, may hold credentials)")
            flagged_dirs |= bad_dirs
            continue
        checked += 1
        suf = p.suffix.lower()
        if suf in FORBIDDEN_SUFFIXES:
            failures.append(f"{p.relative_to(ROOT)}: forbidden file extension '{suf}'")
            continue
        if "secret" in p.name.lower() and p.name != "audit_no_secrets.py":
            failures.append(f"{p.relative_to(ROOT)}: forbidden filename containing 'secret'")
            continue

        if suf in (".jpg", ".jpeg"):
            failures.extend(check_jpeg_clean(p))
        elif suf == ".png":
            failures.extend(check_png_clean(p))
        elif suf == ".stl":
            failures.extend(check_stl_header(p))
        else:
            if p.resolve() == Path(__file__).resolve():
                # this script holds regex literals that would match themselves; check it for private values only
                failures.extend(i for i in check_text_file(p) if "private value" in i)
                continue
            failures.extend(check_text_file(p))

    if failures:
        print(f"AUDIT FAILED ({len(failures)} issue(s) across {checked} files):", file=sys.stderr)
        for f in failures:
            print(f"  [FAIL] {f}", file=sys.stderr)
        return 1

    print(f"AUDIT PASSED: {checked} files, {len(PRIVATE_VALUES)} private values checked, 0 pattern hits, 0 image metadata, 0 raw binaries.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Structural integrity checks for a no-music Space Cadet APK."""
from pathlib import Path
from zipfile import ZipFile
import sys

if len(sys.argv) != 3 or sys.argv[2] not in {"arm64", "universal"}:
    raise SystemExit("Usage: verify-apk.py APK_PATH arm64|universal")

apk = Path(sys.argv[1])
mode = sys.argv[2]
if not apk.is_file() or apk.stat().st_size == 0:
    raise SystemExit(f"APK missing or empty: {apk}")

with ZipFile(apk) as z:
    bad = z.testzip()
    if bad:
        raise SystemExit(f"ZIP integrity failure at {bad}")
    names = z.namelist()
    base_names = {Path(n).name for n in names}
    required = {"PINBALL.DAT", "FONT.DAT", "table.bmp", "PINBALL.MID", "PINBALL2.MID"}
    missing = sorted(required - base_names)
    if missing:
        raise SystemExit(f"Required original game assets missing: {missing}")
    if any(n.lower().endswith("/pinball.mp3") or n.lower() == "assets/pinball.mp3" for n in names):
        raise SystemExit("Background MP3 unexpectedly remains in APK")
    wavs = [n for n in names if n.lower().endswith(".wav")]
    if len(wavs) < 50:
        raise SystemExit(f"Too few WAV sound effects found: {len(wavs)}")
    abi_dirs = sorted({n.split("/")[1] for n in names if n.startswith("lib/") and len(n.split("/")) > 2})
    expected = ["arm64-v8a"] if mode == "arm64" else ["arm64-v8a", "armeabi-v7a", "x86", "x86_64"]
    if abi_dirs != expected:
        raise SystemExit(f"Unexpected native ABI set: {abi_dirs}; expected {expected}")
    native_libs = [n for n in names if n.startswith("lib/") and n.endswith(".so")]
    if not any("SpaceCadetPinball" in n for n in native_libs):
        raise SystemExit("Native SpaceCadetPinball engine library missing")
    print(f"PASS: {apk.name}")
    print(f"APK bytes: {apk.stat().st_size}")
    print(f"Native ABIs: {', '.join(abi_dirs)}")
    print(f"Native libraries: {len(native_libs)}")
    print(f"Retained WAV effects: {len(wavs)}")
    print(f"Required game assets: {len(required)}/{len(required)}")
    print("Background MP3: absent")

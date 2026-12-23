#!/usr/bin/env python3
"""Structural integrity checks for the compact ARM64 Space Cadet APK."""
from pathlib import Path
from zipfile import ZipFile
import sys

if len(sys.argv) != 3 or sys.argv[2] != "arm64":
    raise SystemExit("Usage: verify-apk.py APK_PATH arm64")

apk = Path(sys.argv[1])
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

    artwork_entries = [
        n for n in names
        if n.startswith("res/") and "hud_pilot" in Path(n).name
    ]
    if not artwork_entries:
        raise SystemExit("The user's pilot-in-spacecraft HUD artwork is missing from the APK")
    artwork_data = z.read(artwork_entries[0])
    is_webp = artwork_data[:4] == b"RIFF" and artwork_data[8:12] == b"WEBP"
    is_png = artwork_data.startswith(b"\x89PNG\r\n\x1a\n")
    if not (is_webp or is_png):
        raise SystemExit(
            f"HUD artwork resource has an unexpected or invalid image format: {artwork_entries[0]}"
        )
    if len(artwork_data) < 1000:
        raise SystemExit("Packaged HUD artwork is unexpectedly small or truncated")

    if any(n.lower().endswith("/pinball.mp3") or n.lower() == "assets/pinball.mp3" for n in names):
        raise SystemExit("Optional MP3 soundtrack unexpectedly remains in APK")

    wavs = [n for n in names if n.lower().endswith(".wav")]
    if len(wavs) < 50:
        raise SystemExit(f"Too few WAV sound effects found: {len(wavs)}")

    abi_dirs = sorted({n.split("/")[1] for n in names if n.startswith("lib/") and len(n.split("/")) > 2})
    expected = ["arm64-v8a"]
    if abi_dirs != expected:
        raise SystemExit(f"Unexpected native ABI set: {abi_dirs}; expected {expected}")

    native_libs = [n for n in names if n.startswith("lib/") and n.endswith(".so")]
    if not any("SpaceCadetPinball" in n for n in native_libs):
        raise SystemExit("Native SpaceCadetPinball engine library missing")

    dex_files = [n for n in names if n.startswith("classes") and n.endswith(".dex")]
    dex_bytes = b"".join(z.read(n) for n in dex_files)
    if b"com/google/firebase" in dex_bytes or b"com.google.firebase" in dex_bytes:
        raise SystemExit("Firebase analytics code remains in the APK")

    print(f"PASS: {apk.name}")
    print(f"APK bytes: {apk.stat().st_size}")
    print(f"Native ABIs: {', '.join(abi_dirs)}")
    print(f"Native libraries: {len(native_libs)}")
    print(f"Retained WAV effects: {len(wavs)}")
    print(f"Required original game assets: {len(required)}/{len(required)}")
    print("User-supplied HUD pilot artwork: present")
    print("Optional MP3: absent")
    print("Firebase telemetry: absent")

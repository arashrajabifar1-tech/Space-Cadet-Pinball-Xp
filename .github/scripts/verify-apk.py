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
    required = {"PINBALL.DAT", "FONT.DAT", "table.bmp", "PINBALL.MID.bin", "PINBALL2.MID.bin"}
    missing = sorted(required - base_names)
    if missing:
        raise SystemExit(f"Required original game assets missing: {missing}")

    if any(n.lower().endswith("/pinball.mp3") or n.lower() == "assets/pinball.mp3" for n in names):
        raise SystemExit("Optional MP3 soundtrack unexpectedly remains in APK")

    wavs = [n for n in names if n.lower().endswith(".wav.bin")]
    midis = [n for n in names if n.lower().endswith(".mid.bin")]
    if len(wavs) != 60:
        raise SystemExit(f"Expected all 60 WAV sound effects, found {len(wavs)}")
    if len(midis) != 2:
        raise SystemExit(f"Expected both original MIDI themes, found {len(midis)}")
    compressed_audio = [n for n in names if n.lower().endswith((".wav.bin", ".mid.bin"))]
    uncompressed_audio = [n for n in compressed_audio if z.getinfo(n).compress_type != 8]
    if uncompressed_audio:
        raise SystemExit(f"Audio assets were not ZIP-deflated: {uncompressed_audio[:5]}")
    audio_raw = sum(z.getinfo(n).file_size for n in compressed_audio)
    audio_packed = sum(z.getinfo(n).compress_size for n in compressed_audio)
    if audio_raw - audio_packed < 200_000:
        raise SystemExit(f"Insufficient lossless audio compression: saved {audio_raw - audio_packed} bytes")

    # Verify that packaging did not alter a single byte of any original WAV/MIDI asset.
    manifest_path = Path(".audio-assets.sha256")
    if not manifest_path.is_file():
        raise SystemExit("Audio byte-integrity manifest is missing")
    import hashlib
    manifest = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        digest, filename = line.split("  ", 1)
        manifest[filename] = digest
    if set(manifest) != {Path(n).name for n in compressed_audio}:
        raise SystemExit("Packaged audio file set differs from the original audio manifest")
    for name in compressed_audio:
        actual = hashlib.sha256(z.read(name)).hexdigest()
        if actual != manifest[Path(name).name]:
            raise SystemExit(f"Audio content changed during packaging: {name}")

    baseline_apk_bytes = 5_114_091
    if apk.stat().st_size > baseline_apk_bytes - 200_000:
        raise SystemExit(
            f"APK reduction is below 200 KB: current {apk.stat().st_size}, "
            f"baseline {baseline_apk_bytes}"
        )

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
    print(f"Retained MIDI themes: {len(midis)}")
    print(f"Lossless audio compression savings: {audio_raw - audio_packed} bytes")
    print(f"Required original game assets: {len(required)}/{len(required)}")
    print("Default HUD artwork: retained")
    print("Optional MP3: absent")
    print("Firebase telemetry: absent")
    print(f"APK reduction vs 1.2.6: {baseline_apk_bytes - apk.stat().st_size} bytes")

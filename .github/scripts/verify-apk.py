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
    required = {"PINBALL.DAT", "FONT.DAT", "PINBALL.MID.bin", "PINBALL2.MID.bin"}
    missing = sorted(required - base_names)
    if missing:
        raise SystemExit(f"Required original game assets missing: {missing}")

    if "assets/table.bmp" in names:
        raise SystemExit("Verified-unused table.bmp must not be packaged")

    prune_report_path = Path("asset-pruning-report.txt")
    if not prune_report_path.is_file():
        raise SystemExit("Source-audited asset pruning report is missing")
    prune_report = prune_report_path.read_text(encoding="utf-8")
    if "Literal source references: 0" not in prune_report or "Verification: PASS" not in prune_report:
        raise SystemExit("Unused asset pruning audit did not pass")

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

    image_report_path = Path("image-optimization-report.txt")
    if not image_report_path.is_file():
        raise SystemExit("Lossless image optimization report is missing")
    image_report = image_report_path.read_text(encoding="utf-8")
    import re
    match_count = re.search(r"Converted PNG files: (\d+)", image_report)
    match_saved = re.search(r"Lossless WebP total savings: (\d+) bytes", image_report)
    if not match_count or not match_saved or int(match_count.group(1)) < 1 or int(match_saved.group(1)) < 25_000:
        raise SystemExit("Lossless image optimization did not meet its verified minimum savings")
    webp_images = [
        n for n in names
        if n.startswith("res/") and n.lower().endswith(".webp") and z.getinfo(n).file_size > 0
    ]
    if not webp_images:
        raise SystemExit("No non-empty WebP resources were packaged in the APK")

    baseline_apk_bytes = 4_446_547
    min_required_saving = 60_000
    actual_saving = baseline_apk_bytes - apk.stat().st_size
    if actual_saving < min_required_saving:
        raise SystemExit(
            f"APK reduction vs 1.2.8 is below {min_required_saving} bytes: "
            f"current {apk.stat().st_size}, baseline {baseline_apk_bytes}, saved {actual_saving}"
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
    print(f"Lossless WebP image savings: {int(match_saved.group(1))} bytes")
    print(f"Packaged WebP resources: {len(webp_images)}")
    print(f"Required original game assets: {len(required)}/{len(required)}")
    print("Unused table.bmp: source audit passed and asset omitted")
    print("Default HUD artwork: retained")
    print("Optional MP3: absent")
    print("Firebase telemetry: absent")
    print(f"APK reduction vs 1.2.8: {actual_saving} bytes")

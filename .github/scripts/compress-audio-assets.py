#!/usr/bin/env python3
"""Package WAV/MIDI assets with DEFLATE while restoring their original filenames on first launch.

The game engine reads extracted files from the app's private files directory. Android's
AssetManager transparently inflates compressed assets when opened as streams, so the
source audio bytes remain unchanged and no lossy transcoding is involved.
"""
from pathlib import Path
import hashlib

root = Path("vendor/android-port/app/src/main/assets")
activity_path = Path("vendor/android-port/app/src/main/java/com/fexed/spacecadetpinball/MainActivity.java")

if not root.is_dir() or not activity_path.is_file():
    raise SystemExit("The Android assets directory or MainActivity.java is missing.")

wavs = sorted(root.glob("*.WAV"))
midis = sorted(root.glob("*.MID"))
if len(wavs) != 60 or len(midis) != 2:
    raise SystemExit(f"Expected 60 WAV and 2 MIDI originals; found {len(wavs)} WAV and {len(midis)} MIDI.")

audio = wavs + midis
manifest_lines = []
for source in audio:
    target = source.with_name(source.name + ".bin")
    if target.exists():
        raise SystemExit(f"Refusing to overwrite an existing compressed asset: {target}")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    manifest_lines.append(f"{digest}  {target.name}")
    source.rename(target)

main = activity_path.read_text(encoding="utf-8")
old = "try (OutputStream os = new FileOutputStream(new File(filesDir, asset))) {"
new = """String outputName = asset;
                        if (asset.endsWith(".WAV.bin") || asset.endsWith(".MID.bin")) {
                            outputName = asset.substring(0, asset.length() - 4);
                        }
                        try (OutputStream os = new FileOutputStream(new File(filesDir, outputName))) {"""
if main.count(old) != 1:
    raise SystemExit("Could not uniquely locate the safe AssetManager extraction point in MainActivity.java.")
main = main.replace(old, new, 1)
if "assetManager.open(asset)" not in main:
    raise SystemExit("MainActivity no longer reads packaged assets through AssetManager.open().")
activity_path.write_text(main, encoding="utf-8")

Path(".audio-assets.sha256").write_text("\n".join(sorted(manifest_lines)) + "\n", encoding="utf-8")
total = sum(p.stat().st_size for p in (list(root.glob("*.WAV.bin")) + list(root.glob("*.MID.bin"))))
print(f"PASS: retained {len(wavs)} WAV effects and {len(midis)} MIDI themes byte-for-byte ({total:,} source bytes).")
print("PASS: compressed assets will be extracted under their original filenames before the native engine starts.")

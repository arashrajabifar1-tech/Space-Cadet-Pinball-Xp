#!/usr/bin/env python3
"""Apply the no-background-music variant to the checked-out upstream Android port."""
from pathlib import Path

root = Path("vendor/android-port")
activity = root / "app/src/main/java/com/fexed/spacecadetpinball/MainActivity.java"
music = root / "app/src/main/assets/PINBALL.mp3"

if not activity.is_file():
    raise SystemExit(f"Missing Android activity: {activity}")

src = activity.read_text(encoding="utf-8")

# Remove the MediaPlayer initialization block from onCreate.
start = src.find("        try {\n            if (PrefsHelper.getMusic()) {")
if start < 0:
    raise SystemExit("Could not locate onCreate background-music initialization")
end_marker = "\n\n        mBinding = ActivityMainBinding.inflate"
end = src.find(end_marker, start)
if end < 0:
    raise SystemExit("Could not locate end of onCreate music initialization")
src = src[:start] + "        // Background music intentionally disabled in SpaceCadet-Reborn." + src[end:]

# Remove the onResume block that reopens PINBALL.mp3.
marker = "        if (PrefsHelper.getMusic()) {"
start = src.find(marker, src.find("protected void onResume()"))
if start < 0:
    raise SystemExit("Could not locate onResume background-music block")
# Find the matching closing brace for the if statement.
brace = src.find("{", start)
depth = 0
end = None
for i in range(brace, len(src)):
    if src[i] == "{":
        depth += 1
    elif src[i] == "}":
        depth -= 1
        if depth == 0:
            end = i + 1
            break
if end is None:
    raise SystemExit("Unbalanced onResume music block")
src = src[:start] + "        // Background music intentionally disabled." + src[end:]

# Keep the pause/play UI functional without dereferencing a null MediaPlayer.
src = src.replace("                if (PrefsHelper.getMusic()) player.pause();",
                  "                // No background music player in this build.")
src = src.replace("                if (PrefsHelper.getMusic()) player.start();",
                  "                // No background music player in this build.")

if "openFd(\"PINBALL.mp3\")" in src:
    raise SystemExit("Music asset is still referenced by MainActivity")

activity.write_text(src, encoding="utf-8")

if music.exists():
    music.unlink()

print("Background music disabled; PINBALL.mp3 excluded from APK assets.")

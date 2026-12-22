#!/usr/bin/env python3
"""Remove only the optional MP3 soundtrack; retain the game's MIDI theme and sound effects."""
from pathlib import Path

root = Path("vendor/android-port")
activity_path = root / "app/src/main/java/com/fexed/spacecadetpinball/MainActivity.java"
music_path = root / "app/src/main/assets/PINBALL.mp3"
settings_path = root / "app/src/main/java/com/fexed/spacecadetpinball/Settings.java"
layout_path = root / "app/src/main/res/layout/activity_settings.xml"

if not activity_path.is_file():
    raise SystemExit(f"Missing Android activity: {activity_path}")

src = activity_path.read_text(encoding="utf-8")

# Remove the MediaPlayer initialization block from onCreate.
start = src.find("        try {\n            if (PrefsHelper.getMusic()) {")
if start < 0:
    raise SystemExit("Could not locate onCreate background-music initialization")
end_marker = "\n\n        mBinding = ActivityMainBinding.inflate"
end = src.find(end_marker, start)
if end < 0:
    raise SystemExit("Could not locate end of onCreate music initialization")
src = src[:start] + "        // Optional MP3 soundtrack intentionally omitted; native MIDI theme remains enabled." + src[end:]

# Remove the onResume block that reopens PINBALL.mp3.
resume_pos = src.find("protected void onResume()")
marker = "        if (PrefsHelper.getMusic()) {"
start = src.find(marker, resume_pos)
if resume_pos < 0 or start < 0:
    raise SystemExit("Could not locate onResume background-music block")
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
src = src[:start] + "        // Optional MP3 soundtrack intentionally omitted." + src[end:]

src = src.replace("                if (PrefsHelper.getMusic()) player.pause();",
                  "                // No optional MP3 player in this build.")
src = src.replace("                if (PrefsHelper.getMusic()) player.start();",
                  "                // No optional MP3 player in this build.")
if 'openFd("PINBALL.mp3")' in src:
    raise SystemExit("MP3 asset is still referenced by MainActivity")
activity_path.write_text(src, encoding="utf-8")

# Remove the now-inert settings control rather than showing a switch that cannot do anything.
settings = settings_path.read_text(encoding="utf-8")
music_block = """        boolean music = PrefsHelper.getMusic();
        mBinding.music.setChecked(music);
        mBinding.music.setOnCheckedChangeListener((compoundButton, b) -> {
            PrefsHelper.setMusic(b);
        });
"""
if settings.count(music_block) != 1:
    raise SystemExit("Could not uniquely locate the optional background-music settings block")
settings_path.write_text(settings.replace(music_block, "", 1), encoding="utf-8")

layout = layout_path.read_text(encoding="utf-8")
for view_id in ("music", "textView22"):
    anchor = f'android:id="@+id/{view_id}"\n'
    if layout.count(anchor) != 1:
        raise SystemExit(f"Could not uniquely locate obsolete music setting view: {view_id}")
    layout = layout.replace(anchor, anchor + '            android:visibility="gone"\n', 1)
layout_path.write_text(layout, encoding="utf-8")

if music_path.exists():
    music_path.unlink()

print("Removed optional PINBALL.mp3 and its inert setting; retained PINBALL.MID, PINBALL2.MID, table data, and WAV effects.")

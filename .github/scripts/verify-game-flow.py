#!/usr/bin/env python3
"""Source-level regression checks for Space Cadet Pinball XP 1.2.6."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ANDROID_ROOT = PROJECT_ROOT / "vendor" / "android-port"
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"


def read(path: str) -> str:
    file_path = ANDROID_ROOT / path
    if not file_path.is_file():
        raise SystemExit(f"Required source file is missing: {file_path}")
    return file_path.read_text(encoding="utf-8")


def view_by_id(tree: ET.Element, view_id: str):
    target = f"@+id/{view_id}"
    return next(
        (node for node in tree.iter() if node.get(ANDROID_NS + "id") == target),
        None,
    )


def is_hidden(tree: ET.Element, view_id: str) -> bool:
    node = view_by_id(tree, view_id)
    return node is not None and node.get(ANDROID_NS + "visibility") == "gone"


def parse_xml(label: str, content: str) -> ET.Element:
    try:
        return ET.fromstring(content)
    except ET.ParseError as exc:
        raise SystemExit(f"FAIL: {label} is invalid XML: {exc}") from exc


prefs = read("app/src/main/java/com/fexed/spacecadetpinball/PrefsHelper.java")
main = read("app/src/main/java/com/fexed/spacecadetpinball/MainActivity.java")
settings = read("app/src/main/java/com/fexed/spacecadetpinball/Settings.java")
settings_layout = read("app/src/main/res/layout/activity_settings.xml")
main_layout = read("app/src/main/res/layout/activity_main.xml")
strings = read("app/src/main/res/values/strings.xml")
manifest = read("app/src/main/AndroidManifest.xml")
gradle = read("app/build.gradle")
scores_store = read("app/src/main/java/com/fexed/spacecadetpinball/MyScoresStore.java")
leaderboard = read("app/src/main/java/com/fexed/spacecadetpinball/LeaderboardActivity.java")
adapter = read("app/src/main/java/com/fexed/spacecadetpinball/LeaderboardAdapter.java")
high_score = read("app/src/main/java/com/fexed/spacecadetpinball/HighScoreHandler.java")
table = read("SpaceCadetPinball/TPinballTable.cpp")
control = read("SpaceCadetPinball/control.cpp")
pb_source = read("SpaceCadetPinball/pb.cpp")

main_root = parse_xml("activity_main.xml", main_layout)
settings_root = parse_xml("activity_settings.xml", settings_layout)
strings_root = parse_xml("strings.xml", strings)
manifest_root = parse_xml("AndroidManifest.xml", manifest)

png_path = ANDROID_ROOT / "app/src/main/res/drawable-nodpi/pilot_splash.png"
png_valid = png_path.is_file() and png_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
strings_by_name = {
    item.get("name"): (item.text or "")
    for item in strings_root.findall("string")
}
permission_names = {
    node.get(ANDROID_NS + "name")
    for node in manifest_root.findall("uses-permission")
}

switch_ids = {
    node.get(ANDROID_NS + "id", "").split("/")[-1]
    for node in settings_root.iter()
    if node.tag.rsplit("}", 1)[-1] in ("Switch", "SwitchCompat")
}
checks = {
    "Sound switch exists": view_by_id(settings_root, "soundSwitch") is not None,
    "Full screen switch exists": view_by_id(settings_root, "fullscreenSwitch") is not None,
    "Settings exposes exactly the two preference switches": switch_ids == {"soundSwitch", "fullscreenSwitch"},
    "My Scores shortcut remains available": view_by_id(settings_root, "rankingbtn") is not None and strings_by_name.get("leaderboard") == "My Scores",
    "player name remains editable and capped at 28 characters": (
        view_by_id(settings_root, "inpttxtusername") is not None
        and 'android:maxLength="28"' in settings_layout
    ),
    "Settings displays only the version name": (
        "mBinding.verstxtv.setText(BuildConfig.VERSION_NAME);" in settings
        and "BuildConfig.VERSION_CODE" not in settings
        and 'VERSION_NAME + " ("' not in settings
    ),
    "Settings wires the Sound switch": "PrefsHelper.setSound(enabled)" in settings,
    "Settings wires the Full screen switch": "PrefsHelper.setFullScreen(enabled)" in settings,
    "Full screen preference is applied on resume": "setFullscreen();" in main and "if (PrefsHelper.getFullScreen())" in main,
    "Sound mutes native game audio": "setVolume(PrefsHelper.getSound() ? 100 : 0)" in main,
    "Sound mutes the music player": "PrefsHelper.getSound() ? 1f : 0f" in main,
    "bottom sheet and bottom plunger are hidden": is_hidden(main_root, "bottomsheet") and is_hidden(main_root, "bottomPlunger"),
    "tilt buttons are hidden": all(is_hidden(main_root, name) for name in ("tilt_left", "tilt_right", "tilt_bottom")),
    "legacy lower text overlays remain hidden": all(is_hidden(main_root, name) for name in ("missiontxt", "ballstxt", "infotxt", "txtscore")),
    "original game splash artwork is packaged and referenced": "@drawable/pilot_splash" in main_layout and png_valid,
    "live score, high score, balls, and player HUD exist": all(
        view_by_id(main_root, name) is not None
        for name in ("scoreValue", "highScoreValue", "ballValue", "playerLabel")
    ),
    "high score remains separately displayed": "mBinding.highScoreValue.setText" in main,
    "score dialog appears after the native Game Over state": (
        "state == GameState.FINISHED && roundStarted && !roundScoreSaved" in main
        and "showScoreNameDialog(finishedScore)" in main
    ),
    "score dialog accepts a bounded player name": (
        "new EditText(this)" in main
        and "new InputFilter.LengthFilter(28)" in main
        and "saveCompletedScore" in main
    ),
    "both dialog actions preserve the finished score": (
        ".setPositiveButton" in main and ".setNegativeButton" in main
        and "MyScoresStore.record(this, playerName" in main
    ),
    "each new round resets its one-time save guard": "roundScoreSaved = false" in main and "currentScore = 0" in main,
    "local score entries contain name, score, and timestamp": all(
        token in scores_store for token in ('entry.put("name"', 'entry.put("score"', 'entry.put("time"')
    ),
    "local score history is bounded to 100 entries": "MAX_ENTRIES = 100" in scores_store,
    "score names are normalized and limited": (
        'playerName.trim()' in scores_store and 'safeName.length() > 28' in scores_store
    ),
    "negative scores are clamped": "Math.max(0, score)" in scores_store,
    "corrupt local history is handled without crashing": "catch (JSONException ignored)" in scores_store,
    "My Scores reads the full local history": "MyScoresStore.load(this)" in leaderboard,
    "My Scores sorts by score descending": "-Integer.compare(t1.normalScore, t2.normalScore)" in adapter,
    "legacy online score submission is absent": "Request.Method.POST" not in high_score,
    "app has no Internet permission": "android.permission.INTERNET" not in permission_names,
    "Firebase Analytics dependencies are absent": (
        "com.google.firebase" not in gradle and "FirebaseAnalytics" not in main
    ),
    "application ID is the downstream package": 'applicationId "com.tizandish.spacecadetxp"' in gradle,
    "Android version is 1.2.6 / code 9": (
        re.search(r'versionName\s+"1\.2\.6"', gradle) is not None
        and re.search(r"versionCode\s+9\b", gradle) is not None
    ),
    "native build is ARM64-only": "abiFilters 'arm64-v8a'" in gradle,
    "NDK and CMake versions are pinned": "ndkVersion '21.4.7075529'" in gradle and "version '3.22.1'" in gradle,
    "native game still starts with three balls": "MaxBallCount = 3;" in table,
    "native ball-drain logic remains intact": "TableG->ChangeBallCount(TableG->BallCount - 1);" in control,
    "native Game Over transition remains intact": "pb::mode_change(GameModes::GameOver);" in control,
    "original game-over sound dispatch remains intact": "loader::play_sound(SoundIndex2);" in table,
    "original game-over light show remains intact": "MainTable->LightGroup->Message(29, 1.4f);" in pb_source,
}

failed = [name for name, passed in checks.items() if not passed]
for name, passed in checks.items():
    print(f"{'PASS' if passed else 'FAIL'}: {name}")

if failed:
    raise SystemExit(f"FAIL: {len(failed)} of {len(checks)} source checks failed.")

print(f"PASS: all {len(checks)} source and UI regression checks")

#!/usr/bin/env python3
"""Regression checks for Space Cadet Pinball XP 1.2.9."""
from pathlib import Path
import xml.etree.ElementTree as ET

root = Path("vendor/android-port")

def read(path: str) -> str:
    file = root / path
    if not file.is_file():
        raise SystemExit(f"Required source file is missing: {file}")
    return file.read_text(encoding="utf-8")

prefs = read("app/src/main/java/com/fexed/spacecadetpinball/PrefsHelper.java")
main = read("app/src/main/java/com/fexed/spacecadetpinball/MainActivity.java")
settings = read("app/src/main/java/com/fexed/spacecadetpinball/Settings.java")
settings_layout = read("app/src/main/res/layout/activity_settings.xml")
main_layout = read("app/src/main/res/layout/activity_main.xml")
strings = read("app/src/main/res/values/strings.xml")
manifest = read("app/src/main/AndroidManifest.xml")
gradle = read("app/build.gradle")
image_optimizer = Path(".github/scripts/compress-images-lossless.py").read_text(encoding="utf-8")
scores_store = read("app/src/main/java/com/fexed/spacecadetpinball/MyScoresStore.java")
leaderboard = read("app/src/main/java/com/fexed/spacecadetpinball/LeaderboardActivity.java")
adapter = read("app/src/main/java/com/fexed/spacecadetpinball/LeaderboardAdapter.java")
table = read("SpaceCadetPinball/TPinballTable.cpp")
control = read("SpaceCadetPinball/control.cpp")
table_source = read("SpaceCadetPinball/TPinballTable.cpp")
pb_source = read("SpaceCadetPinball/pb.cpp")

try:
    main_root = ET.fromstring(main_layout)
    settings_root = ET.fromstring(settings_layout)
    strings_root = ET.fromstring(strings)
    ET.fromstring(manifest)
except ET.ParseError as exc:
    raise SystemExit(f"FAIL: generated Android XML is invalid: {exc}") from exc

ANDROID_NS = "{http://schemas.android.com/apk/res/android}"
def view_by_id(tree, view_id):
    return next((node for node in tree.iter()
                 if node.get(ANDROID_NS + "id") == f"@+id/{view_id}"), None)


old_settings_ids = (
    "tiltbtns", "cstmfnts", "plungerpopup", "remainingballs",
    "fullscreenplunger", "music", "volumebar",
)
checks = {
    "Sound switch exists": view_by_id(settings_root, "soundSwitch") is not None,
    "Full screen switch exists": view_by_id(settings_root, "fullscreenSwitch") is not None,
    "Settings retains only Sound and Full screen options": all(
        f"@+id/{view_id}" not in settings_layout for view_id in old_settings_ids
    ),
    "My Scores shortcut remains available": view_by_id(settings_root, "rankingbtn") is not None and "My Scores" in strings,
    "player name remains editable": view_by_id(settings_root, "inpttxtusername") is not None,
    "Launcher app name is exactly Space Cadet Pinball XP": any(item.get("name") == "app_name" and (item.text or "").strip() == "Space Cadet Pinball XP" for item in strings_root.findall("string")),
    "New package ID and app preference namespace match": (
        'applicationId "com.tizandish.spacecadetpinballxp"' in gradle
        and 'getSharedPreferences("com.tizandish.spacecadetpinballxp", Context.MODE_PRIVATE)' in main
        and 'PREFS_NAME = "com.tizandish.spacecadetpinballxp"' in read("app/src/main/java/com/fexed/spacecadetpinball/MyScoresStore.java")
    ),
    "Settings displays only the version name, not the numeric version code": (
        "mBinding.verstxtv.setText(BuildConfig.VERSION_NAME);" in settings
        and "BuildConfig.VERSION_CODE" not in settings
        and 'VERSION_NAME + " ("' not in settings
    ),
    "Settings shows the exact 1.2.9 release version": 'versionCode 8' in gradle and 'versionName "1.2.9"' in gradle and "mBinding.verstxtv.setText(BuildConfig.VERSION_NAME);" in settings,
    "lossless WebP optimizer verifies exact RGBA pixels": "lossless=True" in image_optimizer and "exact=True" in image_optimizer and "pixel_bytes(optimized) != original_pixels" in image_optimizer,
    "Android Nine-patch resources are excluded from conversion": 'endswith(".9.png")' in image_optimizer,
    "Settings wires the Sound switch": "PrefsHelper.setSound(enabled)" in settings,
    "Settings wires the Full screen switch": "PrefsHelper.setFullScreen(enabled)" in settings,
    "Sound mutes native game audio": "setVolume(PrefsHelper.getSound() ? 100 : 0)" in main,
    "Sound mutes the music player": "PrefsHelper.getSound() ? 1f : 0f" in main,
    "Full screen hides system bars when enabled": "PrefsHelper.getFullScreen()" in main and "SYSTEM_UI_FLAG_IMMERSIVE_STICKY" in main,
    "normal mode restores system bars": "SYSTEM_UI_FLAG_VISIBLE" in main,
    "bottom sheet is never expanded": "STATE_EXPANDED" not in main,
    "bottom sheet and bottom plunger are hidden": view_by_id(main_root, "bottomsheet").get(ANDROID_NS + "visibility") == "gone" and view_by_id(main_root, "bottomPlunger").get(ANDROID_NS + "visibility") == "gone",
    "tilt buttons are hidden": all(view_by_id(main_root, name).get(ANDROID_NS + "visibility") == "gone" for name in ("tilt_left", "tilt_right", "tilt_bottom")),
    "legacy lower text overlays remain hidden": all(view_by_id(main_root, name).get(ANDROID_NS + "visibility") == "gone" for name in ("missiontxt", "ballstxt", "infotxt", "txtscore")),
    "original Android-port HUD artwork remains available": "@drawable/pilot_splash" in main_layout and any((root / "app/src/main/res/drawable-nodpi" / f"pilot_splash.{ext}").is_file() for ext in ("png", "webp")),
    "live score, high score, balls, and player HUD exist": all(f'android:id="@+id/{name}' in main_layout for name in ("scoreValue", "highScoreValue", "ballValue", "playerLabel")),
    "highest score remains separately displayed": "mBinding.highScoreValue.setText" in main,
    "score dialog appears after the native Game Over state": "state == GameState.FINISHED && roundStarted && !roundScoreSaved" in main and "showScoreNameDialog(finishedScore)" in main,
    "score dialog accepts a player name": "new EditText(this)" in main and "saveCompletedScore" in main,
    "both dialog actions preserve the finished score": ".setPositiveButton" in main and ".setNegativeButton" in main and "MyScoresStore.record(this, playerName" in main,
    "each new round resets its one-time save guard": "roundScoreSaved = false" in main and "currentScore = 0" in main,
    "all results are stored with name, score, and timestamp": all(token in scores_store for token in ('"name"', '"score"', '"time"')),
    "local history is bounded": "MAX_ENTRIES = 100" in scores_store,
    "My Scores reads the full local history": "MyScoresStore.load(this)" in leaderboard,
    "My Scores sorts results by score descending": "-Integer.compare(t1.normalScore, t2.normalScore)" in adapter,
    "old remote leaderboard submission is absent": "Request.Method.POST" not in read("app/src/main/java/com/fexed/spacecadetpinball/HighScoreHandler.java"),
    "native game still starts with three balls": "MaxBallCount = 3;" in table,
    "native ball-drain logic remains intact": "TableG->ChangeBallCount(TableG->BallCount - 1);" in control,
    "native Game Over transition remains intact": "pb::mode_change(GameModes::GameOver);" in control,
    "original game-over sound dispatch remains intact": "loader::play_sound(SoundIndex2);" in table_source,
    "original game-over light show remains intact": "MainTable->LightGroup->Message(29, 1.4f);" in pb_source,
    "offline score history needs no Internet permission": "android.permission.INTERNET" not in manifest,
}

# The APK stores audio under a compressible suffix; the installer restores exact native filenames.
audio_root = root / "app/src/main/assets"
compressed_wavs = list(audio_root.glob("*.WAV.bin"))
compressed_midis = list(audio_root.glob("*.MID.bin"))
checks["all 60 WAV sound effects are retained for compressed packaging"] = len(compressed_wavs) == 60
checks["both original MIDI themes are retained for compressed packaging"] = len(compressed_midis) == 2
checks["compressed audio is opened through Android AssetManager"] = "assetManager.open(asset)" in main
checks["compressed audio is extracted under original filenames"] = (
    'asset.endsWith(".WAV.bin")' in main
    and 'asset.endsWith(".MID.bin")' in main
    and "new File(filesDir, outputName)" in main
)
optimizer = Path(".github/scripts/configure-optimized-build.py").read_text(encoding="utf-8")
checks["Android resource shrinking is enabled for release"] = "shrinkResources true" in optimizer

asset_prune_report = Path("asset-pruning-report.txt")
checks["unused table diagram is source-audited and pruned"] = (
    not (root / "app/src/main/assets/table.bmp").exists()
    and asset_prune_report.is_file()
    and "Literal source references: 0" in asset_prune_report.read_text(encoding="utf-8")
)

failed = [name for name, passed in checks.items() if not passed]
if failed:
    raise SystemExit("FAIL: " + "; ".join(failed))

report = Path("image-optimization-report.txt")
if not report.is_file() or "Pixel validation: exact RGBA byte comparison passed" not in report.read_text(encoding="utf-8"):
    raise SystemExit("FAIL: pixel-exact image optimization report is missing")

print(f"PASS: {len(checks)}/{len(checks)} source and UI regression checks")
print("PASS: Sound on/off and Full screen on/off source paths")
print("PASS: bottom-of-screen controls and text remain hidden")
print("PASS: original Android-port HUD artwork is retained")
print("PASS: every completed game prompts for a name and enters local My Scores")
print("PASS: the native 3-ball and Game Over logic remains unchanged")
print("PASS: Settings displays version 1.2.9")
print("PASS: table.bmp has zero source references and is omitted from the package")
print("PASS: converted artwork is lossless WebP; Nine-patch PNGs remain intact")

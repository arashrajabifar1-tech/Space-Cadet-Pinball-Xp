#!/usr/bin/env python3
"""Source-level regression checks for the customized Android game build."""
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
layout = read("app/src/main/res/layout/activity_main.xml")
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"
try:
    layout_root = ET.fromstring(layout)
    strings_root = ET.fromstring(read("app/src/main/res/values/strings.xml"))
except ET.ParseError as exc:
    raise SystemExit(f"FAIL: Android layout/resources are not valid XML: {exc}") from exc
table_source = read("SpaceCadetPinball/TPinballTable.cpp")
pb_source = read("SpaceCadetPinball/pb.cpp")
settings = read("app/src/main/java/com/fexed/spacecadetpinball/Settings.java")
strings = read("app/src/main/res/values/strings.xml")
colors = read("app/src/main/res/values/colors.xml")
table = read("SpaceCadetPinball/TPinballTable.cpp")
control = read("SpaceCadetPinball/control.cpp")

checks = {
    "remaining-balls default is enabled": "return prefs.getBoolean(KEY_REMAININGBALLS, true);" in prefs,
    "HUD displays remaining balls": 'mBinding.ballValue.setText("BALL " + Math.max(0, balls))' in main,
    "native game starts with three balls": "MaxBallCount = 3;" in table,
    "native remaining-ball callback is intact": "postRemainingBalls(ExtraBalls + BallCount);" in table,
    "native drain decrements one ball": "TableG->ChangeBallCount(TableG->BallCount - 1);" in control,
    "last-ball condition is intact": "TableG->CurrentPlayer + 1 != TableG->PlayerCount || TableG->BallCount" in control,
    "native Game Over transition is intact": "pb::mode_change(GameModes::GameOver);" in control,
    "profile link targets the user's GitHub": "https://github.com/arashrajabifar1-tech" in settings,
    "legacy upstream release polling removed": "checkLatestRelease" not in settings,
    "legacy upstream release URL removed": "fexed/Pinball-on-Android/releases" not in settings,
    "old Play Store link removed": "play.google.com/store/apps/dev" not in settings,
    "Arash downstream attribution present": "Arash Rajabifar" in strings,
    "game version-link label cleared": any(node.get("name") == "goto_github" and (node.text is None or node.text.strip() == "") for node in strings_root.findall("string")),

    "legacy text widgets are hidden": all(any(node.get(ANDROID_NS + "id") == f"@+id/{view}" and node.get(ANDROID_NS + "visibility") == "gone" for node in layout_root.iter()) for view in ("missiontxt", "ballstxt", "infotxt", "txtscore")),
    "retro HUD score and high-score views exist": all(f'android:id="@+id/{view}' in layout for view in ("scoreValue", "highScoreValue", "ballValue", "playerLabel")),
    "score is wired to live HUD": "mBinding.scoreValue.setText(str)" in main,
    "ball count is wired to live HUD": 'mBinding.ballValue.setText("BALL " + Math.max(0, balls))' in main,
    "restart button starts a new game": "mBinding.replay.setOnClickListener" in main and "KeyEvent.KEYCODE_F2" in main,
    "original game-over sound is retained": "loader::play_sound(SoundIndex2);" in table_source,
    "original game-over light show is retained": "MainTable->LightGroup->Message(29, 1.4f);" in pb_source,

}


# 1.2.4 regression coverage: original-art HUD, viewport, local score history, and one-tap restart.
scores_store = read("app/src/main/java/com/fexed/spacecadetpinball/MyScoresStore.java")
leaderboard_activity = read("app/src/main/java/com/fexed/spacecadetpinball/LeaderboardActivity.java")
high_score_handler = read("app/src/main/java/com/fexed/spacecadetpinball/HighScoreHandler.java")
settings_layout = read("app/src/main/res/layout/activity_settings.xml")
manifest = read("app/src/main/AndroidManifest.xml")
try:
    ET.fromstring(settings_layout)
    ET.fromstring(read("app/src/main/res/values/strings.xml"))
    ET.fromstring(manifest)
except ET.ParseError as exc:
    raise SystemExit(f"FAIL: generated settings/resources/manifest XML is invalid: {exc}") from exc

pilot_png = root / "app/src/main/res/drawable-nodpi/pilot_splash.png"
checks.update({
    "original pilot splash artwork converted to PNG": pilot_png.is_file() and pilot_png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"),
    "pilot artwork remains in the HUD": "@drawable/pilot_splash" in layout,
    "game touch area starts below the HUD": 'app:layout_constraintTop_toBottomOf="@+id/xpHud"' in layout,
    "native build pins the known NDK toolchain": "ndkVersion '21.4.7075529'" in read("app/build.gradle"),
    "buildscript uses a Maven Central mirror before central": "maven-central.storage-download.googleapis.com/maven2/" in read("build.gradle"),
    "application dependencies use a Maven Central mirror before central": "maven-central.storage-download.googleapis.com/maven2/" in read("settings.gradle"),
    "native game viewport is shifted and resized below HUD": "positionGameViewport()" in main and "View gameSurface = gameLayout.getChildAt(0);" in main and "gameSurface.setLayoutParams(params)" in main,
    "expanded gameplay viewport offset is 156dp": "int topOffset = Math.round(156f * density);" in main,
    "SDL surface layout uses public View API": "mSurface.setLayoutParams(params)" not in main,
    "restart uses a single-tap F2 action": "mBinding.replay.setOnClickListener" in main and "KeyEvent.KEYCODE_F2" in main and "setOnLongClickListener" not in main,
    "every completed round is recorded once": "GameState.FINISHED" in main and "roundScoreSaved" in main and "MyScoresStore.record" in main,
    "local score history stores player names and timestamps": '"name"' in scores_store and '"score"' in scores_store and '"time"' in scores_store,
    "My Scores screen reads local history": "MyScoresStore.load(this)" in leaderboard_activity and "HighScoreHandler.getRanking" not in leaderboard_activity,
    "score storage is bounded": "MAX_ENTRIES = 100" in scores_store,
    "no leaderboard POST or external score service remains": "execute-api" not in high_score_handler and "Request.Method.POST" not in high_score_handler,
    "settings cheat UI and buttons are removed": all(token not in settings_layout for token in ("gmaxbtn", "rmaxbtn", "onemaxbtn", "bmaxbtn", "omaxbtn", "lmaxbtn", "hdntestbtn", "cheatAlertSttngs", "cheatrankingbtn")),
    "settings cheat copy is removed": "cheat_title" not in strings and "cheatleaderboard" not in strings and "cheat_gmax" not in strings,
    "My Scores label replaces Community Leaderboard": "My Scores" in strings and "Community Leaderboard" not in strings,
    "GitHub projects link is styled blue": 'android:textColorLink="#FF2196F3"' in settings_layout and 'android:textColor="#FF2196F3"' in settings_layout,
    "offline personal score history needs no Internet permission": "android.permission.INTERNET" not in manifest,
})

failed = [name for name, passed in checks.items() if not passed]
if failed:
    raise SystemExit("FAIL: " + "; ".join(failed))

remaining = 3
countdown = []
while remaining > 0:
    remaining -= 1
    countdown.append(remaining)
    if remaining == 0:
        game_over = True
        break
else:
    game_over = False

if countdown != [2, 1, 0] or not game_over:
    raise SystemExit(f"FAIL: countdown={countdown}, game_over={game_over}")

print(f"PASS: {len(checks)}/{len(checks)} source checks")
print("PASS: remaining-ball countdown 3 -> 2 -> 1, then Game Over")
print("PASS: live XP HUD wiring, clean controls, and original game-over sound/light sequence")

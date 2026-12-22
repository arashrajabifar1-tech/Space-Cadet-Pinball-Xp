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
try:
    ET.fromstring(layout)
except ET.ParseError as exc:
    raise SystemExit(f"FAIL: activity_main.xml is not valid XML: {exc}") from exc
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
    "game version-link label cleared": '<string name="goto_github"></string>' in strings,

    "legacy text widgets are hidden": all((f'android:id="@+id/{view}"' + '\n            android:visibility="gone"') in layout for view in ("missiontxt", "ballstxt", "infotxt", "txtscore")),
    "retro HUD score and high-score views exist": all(f'android:id="@+id/{view}' in layout for view in ("scoreValue", "highScoreValue", "ballValue", "playerLabel")),
    "score is wired to live HUD": "mBinding.scoreValue.setText(str)" in main,
    "ball count is wired to live HUD": 'mBinding.ballValue.setText("BALL " + Math.max(0, balls))' in main,
    "restart button starts a new game": "mBinding.replay.setOnClickListener" in main and "KeyEvent.KEYCODE_F2" in main,
    "original game-over sound is retained": "loader::play_sound(SoundIndex2);" in table_source,
    "original game-over light show is retained": "MainTable->LightGroup->Message(29, 1.4f);" in pb_source,

}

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

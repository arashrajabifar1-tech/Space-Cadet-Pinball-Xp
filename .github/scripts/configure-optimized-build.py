#!/usr/bin/env python3
"""Apply the compact, branded Android build profile to the pinned upstream port."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

if len(sys.argv) != 2 or sys.argv[1] != "arm64":
    raise SystemExit("Usage: configure-optimized-build.py arm64")

root = Path("vendor/android-port")

def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one {label}; found {count}. Refusing an unsafe patch.")
    return source.replace(old, new, 1)

# Remove unused test-only and telemetry dependencies from the shipped app.
gradle = (root / "app/build.gradle").read_text(encoding="utf-8")
gradle = replace_once(gradle, "    id 'com.google.gms.google-services'\n", "", "Google Services plugin")
gradle = replace_once(gradle, '        applicationId "com.fexed.spacecadetpinball"\n',
                      '        applicationId "com.tizandish.spacecadetxp"\n', "application ID")
gradle = replace_once(gradle, "        versionCode 13\n", "        versionCode 6\n", "version code")
gradle = replace_once(gradle, '        versionName "2.5"\n', '        versionName "1.2.3"\n', "version name")
gradle = replace_once(gradle, "        testInstrumentationRunner \"androidx.test.runner.AndroidJUnitRunner\"\n",
                      "        testInstrumentationRunner \"androidx.test.runner.AndroidJUnitRunner\"\n        ndk { abiFilters 'arm64-v8a' }\n",
                      "ARM64 ABI insertion point")
gradle = replace_once(gradle, "    implementation platform('com.google.firebase:firebase-bom:31.2.2')\n", "",
                      "Firebase BOM dependency")
gradle = replace_once(gradle, "    implementation 'com.google.firebase:firebase-analytics:21.2.0'\n", "",
                      "Firebase Analytics dependency")
gradle = replace_once(gradle, "    implementation 'androidx.test:core:1.5.0'\n", "",
                      "mis-scoped AndroidX test dependency")
old_release = """        release {
            proguardFiles getDefaultProguardFile('proguard-android.txt'), 'proguard-rules.pro'
            multiDexEnabled true
        }"""
new_release = """        release {
            minifyEnabled true
            shrinkResources true
            signingConfig signingConfigs.debug
            proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'
            multiDexEnabled true
        }"""
gradle = replace_once(gradle, old_release, new_release, "release build type")
(root / "app/build.gradle").write_text(gradle, encoding="utf-8")

top_gradle = (root / "build.gradle").read_text(encoding="utf-8")
top_gradle = replace_once(top_gradle, "        classpath 'com.google.gms:google-services:4.3.15'\n", "",
                          "Google Services build plugin")
(root / "build.gradle").write_text(top_gradle, encoding="utf-8")

# Strip Firebase event collection while preserving the original native game callbacks.
activity_path = root / "app/src/main/java/com/fexed/spacecadetpinball/MainActivity.java"
activity = activity_path.read_text(encoding="utf-8")
patches = [
    ("import com.google.firebase.analytics.FirebaseAnalytics;\n", "", "Firebase import"),
    ("    private FirebaseAnalytics firebaseAnalytics;\n", "", "Firebase field"),
    ("    private int gamesInSession = 0;\n", "", "analytics session counter"),
    ("        firebaseAnalytics = FirebaseAnalytics.getInstance(this);\n        firebaseAnalytics.logEvent(FirebaseAnalytics.Event.APP_OPEN, null);\n", "",
     "app-open analytics initialization"),
    ("                gamesInSession++;\n", "", "analytics session increment"),
    ("                runOnUiThread(() -> firebaseAnalytics.logEvent(FirebaseAnalytics.Event.LEVEL_START, null));\n", "",
     "level-start analytics"),
    ("                runOnUiThread(() -> firebaseAnalytics.logEvent(FirebaseAnalytics.Event.LEVEL_END, null));\n", "",
     "level-end analytics"),
    ("                Bundle bndl = new Bundle();\n                bndl.putInt(FirebaseAnalytics.Param.SCORE, score);\n                runOnUiThread(() -> firebaseAnalytics.logEvent(FirebaseAnalytics.Event.POST_SCORE, bndl));\n", "",
     "score analytics"),
    ("            runOnUiThread(() -> firebaseAnalytics.logEvent(\"cheat_used\", null));\n", "", "cheat analytics"),
]
for old, new, label in patches:
    activity = replace_once(activity, old, new, label)
old_onstop = """    @Override
    protected void onStop() {
        Bundle bndl = new Bundle();
        bndl.putInt("games_per_session", gamesInSession);
        firebaseAnalytics.logEvent("games_per_session", bndl);
        super.onStop();
    }

"""
activity = replace_once(activity, old_onstop, "", "analytics-only onStop override")
# Use a clean preference namespace for this separately installable edition.
activity = replace_once(
    activity,
    'getSharedPreferences("com.fexed.spacecadetpinball", Context.MODE_PRIVATE)',
    'getSharedPreferences("com.tizandish.spacecadetxp", Context.MODE_PRIVATE)',
    "local preferences namespace",
)
activity_path.write_text(activity, encoding="utf-8")

# The shared legacy leaderboard returns a large unpaged JSON document. Parse it away
# from the UI thread and allow a realistic timeout without retrying a heavy request.
score_path = root / "app/src/main/java/com/fexed/spacecadetpinball/HighScoreHandler.java"
score = score_path.read_text(encoding="utf-8")
old_start = """        Response.Listener<String> listener = response -> {
            try {
                JSONArray rankingJSON = new JSONArray(response);"""
new_start = """        Response.Listener<String> listener = response -> {
            new Thread(() -> {
            try {
                JSONArray rankingJSON = new JSONArray(response);"""
score = replace_once(score, old_start, new_start, "leaderboard background parser start")
old_end = """            if (leaderboardActivity != null) leaderboardActivity.onLeaderboardReady(corpus);
        };
        Response.ErrorListener errorListener = error -> {"""
new_end = """            if (leaderboardActivity != null) leaderboardActivity.onLeaderboardReady(corpus);
            }, "spacecadet-leaderboard-parser").start();
        };
        Response.ErrorListener errorListener = error -> {"""
score = replace_once(score, old_end, new_end, "leaderboard background parser end")
score = replace_once(
    score,
    'StringRequest GETRankingRequest = new StringRequest(Request.Method.GET, URL + "dev/ranks/", listener, errorListener);\n',
    'StringRequest GETRankingRequest = new StringRequest(Request.Method.GET, URL + "dev/ranks/", listener, errorListener);\n        GETRankingRequest.setRetryPolicy(new DefaultRetryPolicy(45000, 0, 1.0f));\n',
    "global leaderboard request",
)
score = replace_once(
    score,
    'StringRequest GETRankingRequest = new StringRequest(Request.Method.GET, URL + "dev/ranks/" + PrefsHelper.getUserId(), listener, errorListener);\n',
    'StringRequest GETRankingRequest = new StringRequest(Request.Method.GET, URL + "dev/ranks/" + PrefsHelper.getUserId(), listener, errorListener);\n        GETRankingRequest.setRetryPolicy(new DefaultRetryPolicy(10000, 0, 1.0f));\n',
    "single-player rank request",
)
score_path.write_text(score, encoding="utf-8")

# This release uses the repository's own source of truth; polling the upstream author's releases is obsolete.
settings_path = root / "app/src/main/java/com/fexed/spacecadetpinball/Settings.java"
settings = settings_path.read_text(encoding="utf-8")
settings = replace_once(settings, "        mBinding.gplaytxtv.setOnClickListener(v -> {\n            Intent browserIntent = new Intent(Intent.ACTION_VIEW, Uri.parse(\"https://play.google.com/store/apps/dev?id=6687966458279653723\"));\n            startActivity(browserIntent);\n        });\n        mBinding.githubtxtv.setOnClickListener(v -> {\n            Intent browserIntent = new Intent(Intent.ACTION_VIEW, Uri.parse(\"https://github.com/fexed/Pinball-on-Android/releases/latest\"));\n            startActivity(browserIntent);\n        });", "        mBinding.gplaytxtv.setOnClickListener(v -> {\n            Intent browserIntent = new Intent(Intent.ACTION_VIEW, Uri.parse(\"https://github.com/arashrajabifar1-tech\"));\n            startActivity(browserIntent);\n        });\n        mBinding.githubtxtv.setVisibility(View.GONE);", "legacy external links")
settings = replace_once(settings, "        setContentView(view);\n", "        setContentView(view);\n        mBinding.githubtxtv.setVisibility(View.GONE);\n", "obsolete game-version link visibility")
settings = replace_once(settings, "        checkLatestRelease();\n", "", "upstream update-check call")
method_marker = "    public void checkLatestRelease() {"
if settings.count(method_marker) != 1 or not settings.rstrip().endswith("}"):
    raise SystemExit("Could not safely locate the trailing upstream release-check method")
settings = settings[:settings.index(method_marker)].rstrip() + "\n}\n"
settings_path.write_text(settings, encoding="utf-8")

# Give the downstream edition its own launcher label while retaining upstream credits.
strings_path = root / "app/src/main/res/values/strings.xml"
strings = strings_path.read_text(encoding="utf-8")
strings = replace_once(strings, "<string name=\"app_name\">Space Cadet Pinball</string>",
                       "<string name=\"app_name\">Space Cadet Pinball XP Lite</string>", "launcher name")
strings = replace_once(strings,
    "Current Android port by: fexed, th3vanger</string>",
    "Current Android port by: fexed, th3vanger.\\nCompact Android build integration: Tizandish Studio</string>",
    "upstream credits line")
strings = replace_once(strings, "<string name=\"leaderboard\">Online Leaderboard</string>",
                       "<string name=\"leaderboard\">Community Leaderboard</string>", "shared leaderboard label")
strings = strings.replace(
    'hred="https://play.google.com/store/apps/dev?id=6687966458279653723"',
    'hred="https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp"')
strings = strings.replace(
    'hred="https://github.com/fexed/Pinball-on-Android/releases"',
    'hred="https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp"')
strings = replace_once(strings,
    "<string name=\"goto_googleplay\"><u><a hred=\"https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp\">Check out my other apps!</a></u></string>",
    "<string name=\"goto_googleplay\">Discover my other projects on GitHub</string>",
    "GitHub profile link label")
strings = replace_once(strings,
    "<string name=\"goto_github\"><u><a hred=\"https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp\">Check out the latest version</a></u></string>",
    "<string name=\"goto_github\"></string>",
    "obsolete game-version link")
strings = replace_once(strings,
    "Current Android port by: fexed, th3vanger.\\nCompact Android build integration: Tizandish Studio</string>",
    "Current Android port by: fexed, th3vanger.\\nCompact Android build integration: Tizandish Studio.\\nDownstream reverse-engineering study and Android customization by: Arash Rajabifar</string>",
    "Arash downstream credit")
strings = replace_once(strings,
    "<string name=\"howtoplay\">Tap anywhere on the screen to use the plunger or the two levers, and aim for the high score!</string>",
    "<string name=\"howtoplay\">Use the left and right flippers to keep the ball in play, tap the plunger to launch, and aim for the high score. Your remaining balls count down from 3 to 2 to 1; the game ends after the final ball is lost.</string>",
    "gameplay instructions")
strings_path.write_text(strings, encoding="utf-8")

# Apply the green accent palette consistently to Material buttons and custom-font HUD text.
colors_path = root / "app/src/main/res/values/colors.xml"
colors = colors_path.read_text(encoding="utf-8")
colors = replace_once(colors, "#FFBB86FC", "#FF81C784", "light green HUD accent")
colors = replace_once(colors, "#FF6200EE", "#FF2E7D32", "primary green accent")
colors = replace_once(colors, "#FF3700B3", "#FF1B5E20", "dark green primary accent")
colors_path.write_text(colors, encoding="utf-8")

# Show remaining lives (3, 2, 1) by default on a fresh install.
prefs_path = root / "app/src/main/java/com/fexed/spacecadetpinball/PrefsHelper.java"
prefs = prefs_path.read_text(encoding="utf-8")
prefs = replace_once(prefs, "return prefs.getBoolean(KEY_REMAININGBALLS, false);",
                     "return prefs.getBoolean(KEY_REMAININGBALLS, true);",
                     "default remaining-balls preference")
prefs_path.write_text(prefs, encoding="utf-8")

# This file configures Firebase only; the compact edition has no telemetry SDK.
google_services = root / "app/google-services.json"
if google_services.exists():
    google_services.unlink()

rules_file = root / "app/proguard-rules.pro"
rules = rules_file.read_text(encoding="utf-8")
keep = """
# JNI entry points are looked up by name from the native game engine.
-keep class com.fexed.spacecadetpinball.JNIEntryPoint { *; }
# SDL Java classes are referenced by the native SDL runtime.
-keep class org.libsdl.app.** { *; }
-keepclasseswithmembernames class * {
    native <methods>;
}
"""
if "JNI entry points are looked up by name" not in rules:
    rules_file.write_text(rules.rstrip() + "\n" + keep, encoding="utf-8")


# Build a compact, live XP-style scoreboard above the game viewport.
layout_path = root / "app/src/main/res/layout/activity_main.xml"
layout = layout_path.read_text(encoding="utf-8")
for view_id in ("missiontxt", "ballstxt", "infotxt", "txtscore"):
    layout = replace_once(layout, f'android:id="@+id/{view_id}"',
        f'android:id="@+id/{view_id}"\n            android:visibility="gone"', f"hide legacy {view_id}")
layout = replace_once(layout, 'android:text="@string/left"', 'android:text=""', "hide left-flipper text")
layout = replace_once(layout, 'android:text="@string/right"', 'android:text=""', "hide right-flipper text")
hud = """        <LinearLayout
            android:id="@+id/xpHud"
            android:layout_width="0dp"
            android:layout_height="116dp"
            android:layout_marginStart="8dp"
            android:layout_marginTop="56dp"
            android:layout_marginEnd="8dp"
            android:background="@drawable/xp_hud_frame"
            android:orientation="horizontal"
            android:padding="5dp"
            android:elevation="6dp"
            app:layout_constraintEnd_toEndOf="parent"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toTopOf="parent">
            <LinearLayout
                android:layout_width="0dp"
                android:layout_height="match_parent"
                android:layout_weight="1.25"
                android:background="@drawable/xp_hud_panel"
                android:orientation="vertical"
                android:paddingStart="8dp"
                android:paddingEnd="8dp"
                android:gravity="center_vertical">
                <TextView android:id="@+id/playerLabel" android:layout_width="match_parent"
                    android:layout_height="wrap_content" android:text="PLAYER 1"
                    android:textColor="#FF9B86F5" android:textSize="19sp"
                    android:fontFamily="monospace" android:gravity="start" android:maxLines="1"/>
                <TextView android:id="@+id/scoreValue" android:layout_width="match_parent"
                    android:layout_height="wrap_content" android:text="000000"
                    android:textColor="#FF9B86F5" android:textSize="27sp"
                    android:fontFamily="monospace" android:gravity="start" android:maxLines="1"/>
                <TextView android:id="@+id/highScoreValue" android:layout_width="match_parent"
                    android:layout_height="wrap_content" android:text="HIGH SCORE 0"
                    android:textColor="#FF9B86F5" android:textSize="12sp"
                    android:fontFamily="monospace" android:gravity="start" android:maxLines="1"/>
            </LinearLayout>
            <LinearLayout
                android:layout_width="0dp" android:layout_height="match_parent"
                android:layout_marginStart="5dp" android:layout_weight="1"
                android:background="@drawable/xp_hud_panel" android:orientation="vertical"
                android:gravity="center" android:padding="5dp">
                <TextView android:id="@+id/hudTitle" android:layout_width="match_parent"
                    android:layout_height="wrap_content" android:text="3D PINBALL"
                    android:textColor="#FF9B86F5" android:textSize="18sp"
                    android:fontFamily="monospace" android:gravity="center" android:maxLines="1"/>
                <TextView android:layout_width="match_parent" android:layout_height="wrap_content"
                    android:text="SPACE CADET" android:textColor="#FF9B86F5"
                    android:textSize="15sp" android:fontFamily="monospace"
                    android:gravity="center" android:maxLines="1"/>
                <TextView android:id="@+id/ballValue" android:layout_width="match_parent"
                    android:layout_height="wrap_content" android:text="BALL 3"
                    android:textColor="#FF9B86F5" android:textSize="24sp"
                    android:fontFamily="monospace" android:gravity="center" android:maxLines="1"/>
            </LinearLayout>
        </LinearLayout>

"""
anchor = '    </androidx.constraintlayout.widget.ConstraintLayout>\n\n    <androidx.constraintlayout.widget.ConstraintLayout\n        android:id="@+id/bottomsheet"'
layout = replace_once(layout, anchor, hud + anchor, "insert XP HUD")
layout_path.write_text(layout, encoding="utf-8")
try:
    ET.parse(layout_path)
except ET.ParseError as exc:
    raise SystemExit(f"Generated Android layout is invalid XML: {exc}") from exc
drawable_dir = root / "app/src/main/res/drawable"
(drawable_dir / "xp_hud_frame.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#FF777777"/>
    <stroke android:width="2dp" android:color="#FFD0D0D0"/>
    <corners android:radius="2dp"/>
</shape>
""", encoding="utf-8")
(drawable_dir / "xp_hud_panel.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#FF050505"/>
    <stroke android:width="2dp" android:color="#FFB7B7B7"/>
    <corners android:radius="1dp"/>
</shape>
""", encoding="utf-8")

activity = activity_path.read_text(encoding="utf-8")
activity = replace_once(activity,
    'mBinding.replay.setOnClickListener(view -> {\n            Toast.makeText(getContext(), R.string.restartprompt, Toast.LENGTH_SHORT).show();\n        });',
    'mBinding.replay.setOnClickListener(view -> {\n            SDLActivity.onNativeKeyDown(KeyEvent.KEYCODE_F2);\n            SDLActivity.onNativeKeyUp(KeyEvent.KEYCODE_F2);\n            PrefsHelper.setCheatsUsed(false);\n            mBinding.cheatAlert.setVisibility(View.INVISIBLE);\n        });',
    "make restart button perform a new game")
activity = replace_once(activity,
    'if (type == 1) runOnUiThread(() -> mBinding.missiontxt.setText(fstr));\n            else runOnUiThread(() -> mBinding.infotxt.setText(fstr));',
    '// Legacy native mission/status text is intentionally not shown in the compact XP HUD.',
    "suppress legacy mission and status text")
activity = replace_once(activity,
    'if (type == 1) runOnUiThread(() -> mBinding.missiontxt.setText(""));\n            else runOnUiThread(() -> mBinding.infotxt.setText(""));',
    '// Legacy native text overlays are intentionally hidden.',
    "suppress legacy text clearing callbacks")
activity = replace_once(activity,
    'String str = "" + score;\n            runOnUiThread(() -> mBinding.txtscore.setText(str));',
    'String str = String.format(java.util.Locale.US, "%,d", score);\n            runOnUiThread(() -> {\n                mBinding.scoreValue.setText(str);\n                mBinding.highScoreValue.setText(getString(R.string.highscore) + " " + String.format(java.util.Locale.US, "%,d", Math.max(PrefsHelper.getHighScore(), score)));\n            });',
    "live score and high-score HUD update")
activity = replace_once(activity,
    'remainingBalls = balls;\n            if (PrefsHelper.getRemainingBalls()) {\n                String str = getString(R.string.remainingballs, balls);\n                runOnUiThread(() -> mBinding.ballstxt.setText(str));\n            }',
    'remainingBalls = balls;\n            runOnUiThread(() -> mBinding.ballValue.setText("BALL " + Math.max(0, balls)));',
    "remaining-ball HUD update")
activity = replace_once(activity,
    'private void setBallsText() {\n        if (!PrefsHelper.getRemainingBalls()) {\n            String str = getString(R.string.balls, ballCount);\n            mBinding.ballstxt.setText(str);\n        } else {\n            String str = getString(R.string.remainingballs, remainingBalls);\n            mBinding.ballstxt.setText(str);\n        }\n    }',
    'private void setBallsText() {\n        mBinding.ballValue.setText("BALL " + Math.max(0, remainingBalls));\n        mBinding.highScoreValue.setText(getString(R.string.highscore) + " " + String.format(java.util.Locale.US, "%,d", PrefsHelper.getHighScore()));\n    }',
    "initialize XP HUD ball and record values")
activity = replace_once(activity,
    'mBinding.ballstxt.setTypeface(ResourcesCompat.getFont(getContext(), R.font.bauhauscheavy));',
    'mBinding.ballstxt.setTypeface(ResourcesCompat.getFont(getContext(), R.font.bauhauscheavy));\n            mBinding.playerLabel.setTypeface(ResourcesCompat.getFont(getContext(), R.font.bauhauscheavy));\n            mBinding.scoreValue.setTypeface(ResourcesCompat.getFont(getContext(), R.font.bauhauscheavy));\n            mBinding.highScoreValue.setTypeface(ResourcesCompat.getFont(getContext(), R.font.bauhauscheavy));\n            mBinding.hudTitle.setTypeface(ResourcesCompat.getFont(getContext(), R.font.bauhauscheavy));\n            mBinding.ballValue.setTypeface(ResourcesCompat.getFont(getContext(), R.font.bauhauscheavy));',
    "apply retro font to XP HUD")
activity = replace_once(activity,
    'mBinding.ballstxt.setTypeface(Typeface.DEFAULT);',
    'mBinding.ballstxt.setTypeface(Typeface.DEFAULT);\n            mBinding.playerLabel.setTypeface(Typeface.MONOSPACE);\n            mBinding.scoreValue.setTypeface(Typeface.MONOSPACE);\n            mBinding.highScoreValue.setTypeface(Typeface.MONOSPACE);\n            mBinding.hudTitle.setTypeface(Typeface.MONOSPACE);\n            mBinding.ballValue.setTypeface(Typeface.MONOSPACE);',
    "fallback font for XP HUD")
activity_path.write_text(activity, encoding="utf-8")

table_cpp = (root / "SpaceCadetPinball/TPinballTable.cpp").read_text(encoding="utf-8")
pb_cpp = (root / "SpaceCadetPinball/pb.cpp").read_text(encoding="utf-8")
if "case 1022:" not in table_cpp or "loader::play_sound(SoundIndex2);" not in table_cpp:
    raise SystemExit("Original game-over sound dispatch is missing; refusing an unrelated substitute.")
if "MainTable->LightGroup->Message(29, 1.4f);" not in pb_cpp:
    raise SystemExit("Original game-over light-show dispatch is missing.")

table_cpp = (root / "SpaceCadetPinball/TPinballTable.cpp").read_text(encoding="utf-8")
control_cpp = (root / "SpaceCadetPinball/control.cpp").read_text(encoding="utf-8")
main_activity = (root / "app/src/main/java/com/fexed/spacecadetpinball/MainActivity.java").read_text(encoding="utf-8")
if "MaxBallCount = 3;" not in table_cpp:
    raise SystemExit("Expected the original three-ball game setup")
if "postRemainingBalls(ExtraBalls + BallCount);" not in table_cpp:
    raise SystemExit("Remaining-ball count is no longer forwarded to Android")
if "TableG->ChangeBallCount(TableG->BallCount - 1);" not in control_cpp:
    raise SystemExit("Native ball-drain decrement was not found")
if "TableG->CurrentPlayer + 1 != TableG->PlayerCount || TableG->BallCount" not in control_cpp:
    raise SystemExit("Native final-ball/game-over branch changed")
if "pb::mode_change(GameModes::GameOver);" not in control_cpp:
    raise SystemExit("Native Game Over state transition was not found")
if 'mBinding.ballValue.setText("BALL " + Math.max(0, balls))' not in main_activity:
    raise SystemExit("Android remaining-ball HUD display path is missing")

print("PASS: verified the 3 -> 2 -> 1 remaining-ball display path and native Game Over transition.")

# Keep all three visible controls in a clean top row, outside the scoreboard.
layout = replace_once(
    layout,
    'app:layout_constraintStart_toStartOf="@+id/replay"',
    'app:layout_constraintStart_toEndOf="@+id/replay"',
    "move pause beside restart",
)
layout = replace_once(
    layout,
    'app:layout_constraintTop_toBottomOf="@+id/replay"',
    'app:layout_constraintTop_toTopOf="parent"',
    "align pause with top controls",
)
layout_path.write_text(layout, encoding="utf-8")

# Hide optional tilt buttons so the only visible controls are restart, pause, and settings.
activity = activity_path.read_text(encoding="utf-8")
old_tilt = """    private void setTiltButtons() {
        if (PrefsHelper.getTiltButtons()) {
            mBinding.tiltLeft.setVisibility(View.VISIBLE);
            mBinding.tiltRight.setVisibility(View.VISIBLE);
            mBinding.tiltBottom.setVisibility(View.VISIBLE);
        } else {
            mBinding.tiltLeft.setVisibility(View.GONE);
            mBinding.tiltRight.setVisibility(View.GONE);
            mBinding.tiltBottom.setVisibility(View.GONE);
        }
    }"""
new_tilt = """    private void setTiltButtons() {
        mBinding.tiltLeft.setVisibility(View.GONE);
        mBinding.tiltRight.setVisibility(View.GONE);
        mBinding.tiltBottom.setVisibility(View.GONE);
    }"""
activity = replace_once(activity, old_tilt, new_tilt, "hide optional tilt buttons")

# Do not let the old text widgets reappear after an orientation change.
old_orientation = """    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);

        if (newConfig.orientation == Configuration.ORIENTATION_LANDSCAPE) {
            mBinding.infotxt.setVisibility(View.GONE);
            mBinding.missiontxt.setVisibility(View.GONE);
            mBinding.txtscore.setVisibility(View.GONE);
            mBinding.ballstxt.setVisibility(View.GONE);
        } else {
            mBinding.infotxt.setVisibility(View.VISIBLE);
            mBinding.missiontxt.setVisibility(View.VISIBLE);
            mBinding.txtscore.setVisibility(View.VISIBLE);
            mBinding.ballstxt.setVisibility(View.VISIBLE);
        }
    }"""
new_orientation = """    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
        mBinding.infotxt.setVisibility(View.GONE);
        mBinding.missiontxt.setVisibility(View.GONE);
        mBinding.txtscore.setVisibility(View.GONE);
        mBinding.ballstxt.setVisibility(View.GONE);
    }"""
activity = replace_once(activity, old_orientation, new_orientation, "keep legacy overlays hidden after rotation")
activity_path.write_text(activity, encoding="utf-8")

print("Configured Space Cadet Pinball XP Lite 1.2.3: validated XML, clean top controls, live XP HUD, original game-over sound/light show.")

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
gradle = replace_once(gradle, "    compileSdk 33\n", "    compileSdk 33\n    ndkVersion '21.4.7075529'\n", "pin the NDK version used by the native Android build")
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
            // Keep the user-supplied HUD artwork and other XML-referenced assets intact.
            signingConfig signingConfigs.debug
            proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'
            multiDexEnabled true
        }"""
gradle = replace_once(gradle, old_release, new_release, "release build type")
(root / "app/build.gradle").write_text(gradle, encoding="utf-8")

top_gradle = (root / "build.gradle").read_text(encoding="utf-8")
top_gradle = replace_once(
    top_gradle,
    "        google()\n        mavenCentral()\n",
    "        google()\n        maven { url 'https://maven-central.storage-download.googleapis.com/maven2/' }\n        mavenCentral()\n",
    "add a Maven Central mirror to the Android buildscript repositories",
)
top_gradle = replace_once(top_gradle, "        classpath 'com.google.gms:google-services:4.3.15'\n", "",
                          "Google Services build plugin")
(root / "build.gradle").write_text(top_gradle, encoding="utf-8")

settings_gradle_path = root / "settings.gradle"
settings_gradle = settings_gradle_path.read_text(encoding="utf-8")
settings_gradle = replace_once(
    settings_gradle,
    "        google()\n        mavenCentral()\n",
    "        google()\n        maven { url 'https://maven-central.storage-download.googleapis.com/maven2/' }\n        mavenCentral()\n",
    "add a Maven Central mirror to application dependency repositories",
)
settings_gradle_path.write_text(settings_gradle, encoding="utf-8")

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
    "Current Android port by: fexed, th3vanger.\nCompact Android build integration: Tizandish Studio</string>",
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
    "Current Android port by: fexed, th3vanger.\nCompact Android build integration: Tizandish Studio</string>",
    "Current Android port by: fexed, th3vanger.\nCompact Android build integration: Tizandish Studio.\nDownstream reverse-engineering study and Android customization by: Arash Rajabifar</string>",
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

print("Applied native Android interface integration and validated game-state callbacks.")


# Local score history, streamlined settings, and a fitted gameplay viewport
import binascii
import re
import struct
import zlib

# Bump the Android package version only after the 1.2.3 baseline has been applied.
gradle = (root / "app/build.gradle").read_text(encoding="utf-8")
gradle = replace_once(gradle, "        versionCode 6\n", "        versionCode 8\n", "1.2.4 version code")
gradle = replace_once(gradle, '        versionName "1.2.3"\n', '        versionName "1.2.5"\n', "1.2.4 version name")
(root / "app/build.gradle").write_text(gradle, encoding="utf-8")

# Convert the original 320x222 8-bit splash artwork into an Android PNG drawable.
def bmp_to_png(source: Path, destination: Path) -> None:
    data = source.read_bytes()
    if data[:2] != b"BM" or len(data) < 54:
        raise SystemExit("The original Space Cadet splash bitmap is missing or invalid.")
    pixel_offset = struct.unpack_from("<I", data, 10)[0]
    dib_size = struct.unpack_from("<I", data, 14)[0]
    width = struct.unpack_from("<i", data, 18)[0]
    raw_height = struct.unpack_from("<i", data, 22)[0]
    planes = struct.unpack_from("<H", data, 26)[0]
    bits = struct.unpack_from("<H", data, 28)[0]
    compression = struct.unpack_from("<I", data, 30)[0]
    colors_used = struct.unpack_from("<I", data, 46)[0]
    height = abs(raw_height)
    if width <= 0 or height <= 0 or planes != 1 or compression != 0 or bits not in (8, 24, 32):
        raise SystemExit(f"Unsupported splash bitmap format: {width}x{height}, {bits}-bit, compression={compression}")
    stride = ((width * bits + 31) // 32) * 4
    if pixel_offset + stride * height > len(data):
        raise SystemExit("The original splash bitmap pixel data is truncated.")
    palette = []
    if bits == 8:
        palette_count = colors_used or 256
        palette_start = 14 + dib_size
        if palette_start + palette_count * 4 > pixel_offset:
            raise SystemExit("The original splash bitmap palette is invalid.")
        for index in range(palette_count):
            blue, green, red, _reserved = struct.unpack_from("<BBBB", data, palette_start + index * 4)
            palette.append((red, green, blue, 255))
    raw = bytearray()
    for y in range(height):
        source_y = y if raw_height < 0 else height - 1 - y
        row_start = pixel_offset + source_y * stride
        raw.append(0)
        for x in range(width):
            p = row_start + x * (bits // 8)
            if bits == 8:
                palette_index = data[p]
                if palette_index >= len(palette):
                    raise SystemExit("The original splash bitmap references an invalid palette entry.")
                red, green, blue, alpha = palette[palette_index]
            elif bits == 24:
                blue, green, red = data[p:p + 3]
                alpha = 255
            else:
                blue, green, red, alpha = data[p:p + 4]
                if alpha == 0:
                    alpha = 255
            raw.extend((red, green, blue, alpha))

    def png_chunk(kind: bytes, payload: bytes) -> bytes:
        body = kind + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", binascii.crc32(body) & 0xFFFFFFFF)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + png_chunk(b"IEND", b"")
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(png)

pilot_source = root / "SpaceCadetPinball/splash_bitmap.bmp"
pilot_drawable = root / "app/src/main/res/drawable-nodpi/pilot_splash.png"
bmp_to_png(pilot_source, pilot_drawable)

# Replace the HUD's placeholder panels with the original pilot artwork beside the live score panel.
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"
APP_NS = "{http://schemas.android.com/apk/res-auto}"
ET.register_namespace("android", "http://schemas.android.com/apk/res/android")
ET.register_namespace("app", "http://schemas.android.com/apk/res-auto")
ET.register_namespace("tools", "http://schemas.android.com/tools")

def node_id(node):
    return node.get(ANDROID_NS + "id", "").split("/")[-1]

layout_tree = ET.parse(layout_path)
layout_root = layout_tree.getroot()
hud = next((node for node in layout_root.iter() if node_id(node) == "xpHud"), None)
game_touch_area = next((node for node in layout_root.iter() if node_id(node) == "linearLayout"), None)
if hud is None or game_touch_area is None:
    raise SystemExit("The XP HUD or gameplay touch area is missing; refusing a layout rewrite.")
for child in list(hud):
    hud.remove(child)
hud.attrib.update({
    ANDROID_NS + "layout_width": "0dp",
    ANDROID_NS + "layout_height": "116dp",
    ANDROID_NS + "layout_marginStart": "8dp",
    ANDROID_NS + "layout_marginTop": "56dp",
    ANDROID_NS + "layout_marginEnd": "8dp",
    ANDROID_NS + "background": "@drawable/xp_hud_frame",
    ANDROID_NS + "orientation": "horizontal",
    ANDROID_NS + "padding": "5dp",
    ANDROID_NS + "elevation": "6dp",
    APP_NS + "layout_constraintEnd_toEndOf": "parent",
    APP_NS + "layout_constraintStart_toStartOf": "parent",
    APP_NS + "layout_constraintTop_toTopOf": "parent",
})
pilot = ET.SubElement(hud, "ImageView", {
    ANDROID_NS + "id": "@+id/pilotImage",
    ANDROID_NS + "layout_width": "108dp",
    ANDROID_NS + "layout_height": "match_parent",
    ANDROID_NS + "contentDescription": "@string/pilot_art_description",
    ANDROID_NS + "scaleType": "fitCenter",
    ANDROID_NS + "adjustViewBounds": "true",
    ANDROID_NS + "src": "@drawable/pilot_splash",
})
panel = ET.SubElement(hud, "FrameLayout", {
    ANDROID_NS + "layout_width": "0dp",
    ANDROID_NS + "layout_height": "match_parent",
    ANDROID_NS + "layout_marginStart": "6dp",
    ANDROID_NS + "layout_weight": "1",
    ANDROID_NS + "background": "@drawable/xp_hud_panel",
})
ET.SubElement(panel, "ImageView", {
    ANDROID_NS + "layout_width": "match_parent",
    ANDROID_NS + "layout_height": "match_parent",
    ANDROID_NS + "src": "@drawable/pilot_splash",
    ANDROID_NS + "scaleType": "centerCrop",
    ANDROID_NS + "alpha": "0.38",
    ANDROID_NS + "contentDescription": "@string/pilot_art_description",
})
overlay = ET.SubElement(panel, "LinearLayout", {
    ANDROID_NS + "layout_width": "match_parent",
    ANDROID_NS + "layout_height": "match_parent",
    ANDROID_NS + "orientation": "vertical",
    ANDROID_NS + "gravity": "center_vertical",
    ANDROID_NS + "paddingStart": "8dp",
    ANDROID_NS + "paddingEnd": "6dp",
})
def hud_text(parent, view_id, value, size, bold=False):
    attrs = {
        ANDROID_NS + "id": "@+id/" + view_id,
        ANDROID_NS + "layout_width": "match_parent",
        ANDROID_NS + "layout_height": "wrap_content",
        ANDROID_NS + "text": value,
        ANDROID_NS + "textColor": "#FF8DFF9A",
        ANDROID_NS + "textSize": size,
        ANDROID_NS + "fontFamily": "monospace",
        ANDROID_NS + "gravity": "start",
        ANDROID_NS + "maxLines": "1",
        ANDROID_NS + "ellipsize": "end",
    }
    if bold:
        attrs[ANDROID_NS + "textStyle"] = "bold"
    ET.SubElement(parent, "TextView", attrs)

hud_text(overlay, "hudTitle", "SPACE CADET", "12sp", True)
hud_text(overlay, "playerLabel", "PLAYER 1", "13sp", True)
hud_text(overlay, "scoreValue", "000000", "24sp", True)
hud_text(overlay, "highScoreValue", "HIGH SCORE 0", "11sp")
hud_text(overlay, "ballValue", "BALL 3", "15sp", True)

# Gameplay starts below the full HUD, rather than underneath it; the touch plane follows the same boundary.
game_touch_area.set(APP_NS + "layout_constraintTop_toBottomOf", "@+id/xpHud")
for node in list(layout_root.iter()):
    if node_id(node) == "playpause":
        node.set(APP_NS + "layout_constraintTop_toTopOf", "parent")
        node.set(APP_NS + "layout_constraintStart_toEndOf", "@+id/replay")
    if node_id(node) == "cheatAlert":
        parent = next((p for p in layout_root.iter() if node in list(p)), None)
        if parent is not None:
            parent.remove(node)
layout_tree.write(layout_path, encoding="utf-8", xml_declaration=True)

# The scoreboard occupies its own top strip; reduce the SDL surface and shift it below the HUD.
activity = activity_path.read_text(encoding="utf-8")
activity = replace_once(
    activity,
    "super.onCreate(savedInstanceState);\n",
    "super.onCreate(savedInstanceState);\n        positionGameViewport();\n",
    "position the native game viewport on activity creation",
)
viewport_method = """    private void positionGameViewport() {
        ViewGroup gameLayout = mLayout;
        if (gameLayout == null || gameLayout.getChildCount() == 0) return;
        View gameSurface = gameLayout.getChildAt(0);
        if (gameSurface == null) return;
        float density = getResources().getDisplayMetrics().density;
        int topOffset = Math.round(156f * density);
        int screenHeight = getResources().getDisplayMetrics().heightPixels;
        int viewportHeight = screenHeight - topOffset;
        if (viewportHeight <= 0) return;
        RelativeLayout.LayoutParams params = new RelativeLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, viewportHeight);
        params.addRule(RelativeLayout.ALIGN_PARENT_TOP);
        params.topMargin = topOffset;
        gameSurface.setLayoutParams(params);
    }

"""
activity = replace_once(activity, "    private void copyAssets(File filesDir) {", viewport_method + "    private void copyAssets(File filesDir) {",
                         "insert standard native game viewport sizing")
activity = replace_once(
    activity,
    "super.onConfigurationChanged(newConfig);\n",
    "super.onConfigurationChanged(newConfig);\n        positionGameViewport();\n",
    "keep native game viewport aligned after rotation",
)

# A single tap on Restart sends the original F2 new-game key immediately. No long press or prompt.
old_long_press = """        mBinding.replay.setOnLongClickListener(view -> {
            SDLActivity.onNativeKeyDown(KeyEvent.KEYCODE_F2);
            SDLActivity.onNativeKeyUp(KeyEvent.KEYCODE_F2);
            PrefsHelper.setCheatsUsed(false);
            mBinding.cheatAlert.setVisibility(View.INVISIBLE);
            return true;
        });

"""
activity = replace_once(activity, old_long_press, "", "remove restart long-press handler")
old_restart_click = """        mBinding.replay.setOnClickListener(view -> {
            SDLActivity.onNativeKeyDown(KeyEvent.KEYCODE_F2);
            SDLActivity.onNativeKeyUp(KeyEvent.KEYCODE_F2);
            PrefsHelper.setCheatsUsed(false);
            mBinding.cheatAlert.setVisibility(View.INVISIBLE);
        });"""
new_restart_click = """        mBinding.replay.setOnClickListener(view -> {
            if (!isPlaying) {
                isPlaying = true;
                resumeNativeThread();
                if (player != null && !player.isPlaying()) player.start();
                mBinding.playpause.setImageDrawable(getContext().getResources().getDrawable(R.drawable.pause));
            }
            SDLActivity.onNativeKeyDown(KeyEvent.KEYCODE_F2);
            SDLActivity.onNativeKeyUp(KeyEvent.KEYCODE_F2);
        });"""
activity = replace_once(activity, old_restart_click, new_restart_click, "make restart a single-tap new game")

# Save every completed game's score with the name selected for that game, not only new personal records.
activity = replace_once(
    activity,
    "    private boolean isPlaying = true;\n",
    "    private boolean isPlaying = true;\n    private int currentScore = 0;\n    private boolean roundStarted = false;\n    private boolean roundScoreSaved = false;\n",
    "add per-round score history state",
)
old_state = """            if (state == GameState.RUNNING) {
            }

            if (state == GameState.FINISHED) {
            }"""
new_state = """            if (state == GameState.RUNNING) {
                roundStarted = true;
                roundScoreSaved = false;
                currentScore = 0;
            }

            if (state == GameState.FINISHED && roundStarted && !roundScoreSaved) {
                roundScoreSaved = true;
                final int finishedScore = currentScore;
                String playerName = PrefsHelper.getUsername("Player 1");
                if (playerName == null || playerName.trim().isEmpty()) playerName = "Player 1";
                final String finishedPlayerName = playerName.trim();
                runOnUiThread(() -> MyScoresStore.record(MainActivity.this, finishedPlayerName, finishedScore));
            }"""
activity = replace_once(activity, old_state, new_state, "record score once when the native game finishes")
activity = replace_once(
    activity,
    'String str = String.format(java.util.Locale.US, "%,d", score);\n',
    'currentScore = Math.max(0, score);\n            String str = String.format(java.util.Locale.US, "%,d", score);\n',
    "track live score for the completed-game history",
)
activity = replace_once(
    activity,
    'mBinding.ballValue.setText("BALL " + Math.max(0, remainingBalls));\n',
    'mBinding.ballValue.setText("BALL " + Math.max(0, remainingBalls));\n        mBinding.playerLabel.setText(PrefsHelper.getUsername("Player 1"));\n',
    "show the currently selected player name in the HUD",
)
activity = replace_once(
    activity,
    '            runOnUiThread(() -> mBinding.cheatAlert.setVisibility(View.VISIBLE));\n',
    "",
    "remove the obsolete cheat warning overlay",
)
activity_path.write_text(activity, encoding="utf-8")

# Store a bounded local history; names are snapshotted for each completed game.
scores_store_path = root / "app/src/main/java/com/fexed/spacecadetpinball/MyScoresStore.java"
scores_store_path.write_text("""package com.fexed.spacecadetpinball;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Date;
import java.util.List;

public final class MyScoresStore {
    private static final String PREFS_NAME = "com.tizandish.spacecadetxp";
    private static final String KEY_HISTORY = "my_scores_history_v1";
    private static final int MAX_ENTRIES = 100;

    private MyScoresStore() { }

    public static synchronized void record(Context context, String playerName, int score) {
        if (context == null) return;
        SharedPreferences prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
        JSONArray previous;
        try {
            previous = new JSONArray(prefs.getString(KEY_HISTORY, "[]"));
        } catch (JSONException ignored) {
            previous = new JSONArray();
        }

        String safeName = playerName == null ? "" : playerName.trim();
        if (safeName.isEmpty()) safeName = "Player 1";
        if (safeName.length() > 28) safeName = safeName.substring(0, 28);

        JSONArray updated = new JSONArray();
        JSONObject entry = new JSONObject();
        try {
            entry.put("name", safeName);
            entry.put("score", Math.max(0, score));
            entry.put("time", System.currentTimeMillis());
            updated.put(entry);
            for (int i = 0; i < previous.length() && updated.length() < MAX_ENTRIES; i++) {
                JSONObject old = previous.optJSONObject(i);
                if (old != null) updated.put(old);
            }
            prefs.edit().putString(KEY_HISTORY, updated.toString()).apply();
        } catch (JSONException ignored) {
            // Keep the existing history intact if an entry cannot be encoded.
        }
    }

    public static synchronized List<LeaderboardElement> load(Context context) {
        ArrayList<LeaderboardElement> result = new ArrayList<>();
        if (context == null) return result;
        SharedPreferences prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
        try {
            JSONArray history = new JSONArray(prefs.getString(KEY_HISTORY, "[]"));
            for (int i = 0; i < history.length(); i++) {
                JSONObject item = history.optJSONObject(i);
                if (item == null) continue;
                String name = item.optString("name", "Player 1");
                int score = Math.max(0, item.optInt("score", 0));
                Date date = new Date(Math.max(0L, item.optLong("time", 0L)));
                result.add(new LeaderboardElement(name, "local-score-" + i, date, score, 0));
            }
        } catch (JSONException ignored) {
            // An empty history is presented as an empty state by My Scores.
        }
        return result;
    }
}
""", encoding="utf-8")

# The former leaderboard screen now displays only this device's saved results.
leaderboard_path = root / "app/src/main/java/com/fexed/spacecadetpinball/LeaderboardActivity.java"
leaderboard_path.write_text("""package com.fexed.spacecadetpinball;

import androidx.appcompat.app.AppCompatActivity;
import androidx.recyclerview.widget.LinearLayoutManager;

import android.os.Bundle;
import android.view.View;

import com.fexed.spacecadetpinball.databinding.ActivityLeaderboardBinding;

import java.util.List;
import java.util.Objects;

public class LeaderboardActivity extends AppCompatActivity {
    private ActivityLeaderboardBinding mBinding;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Objects.requireNonNull(getSupportActionBar()).hide();
        mBinding = ActivityLeaderboardBinding.inflate(getLayoutInflater());
        setContentView(mBinding.getRoot());
        mBinding.list.setLayoutManager(new LinearLayoutManager(this));
        mBinding.titletextview.setText(R.string.my_scores);
        mBinding.rankingdisclaimer.setVisibility(View.GONE);
        mBinding.prevpagebtn.setVisibility(View.GONE);
        mBinding.nextpagebtn.setVisibility(View.GONE);
        mBinding.gotopagebtn.setVisibility(View.GONE);
        mBinding.currpagetxt.setVisibility(View.GONE);
        mBinding.currpositiontxt.setVisibility(View.GONE);
    }

    @Override
    protected void onResume() {
        super.onResume();
        List<LeaderboardElement> scores = MyScoresStore.load(this);
        if (scores.isEmpty()) {
            mBinding.rankingdisclaimer.setText(R.string.no_scores_yet);
            mBinding.rankingdisclaimer.setVisibility(View.VISIBLE);
        } else {
            mBinding.rankingdisclaimer.setVisibility(View.GONE);
        }
        mBinding.list.setAdapter(new LeaderboardAdapter(scores, false, false, 0));
    }
}
""", encoding="utf-8")

# Keep the old native high-score guard, but remove every online score submission.
highscore_path = root / "app/src/main/java/com/fexed/spacecadetpinball/HighScoreHandler.java"
highscore_path.write_text("""package com.fexed.spacecadetpinball;

import android.content.Context;

public final class HighScoreHandler {
    private HighScoreHandler() { }

    static boolean postHighScore(Context context, int score) {
        if (PrefsHelper.getCheatsUsed()) return false;
        int oldScore = PrefsHelper.getHighScore();
        if (score <= oldScore) return false;
        PrefsHelper.setHighScore(score);
        return true;
    }
}
""", encoding="utf-8")

settings_path = root / "app/src/main/java/com/fexed/spacecadetpinball/Settings.java"
settings = settings_path.read_text(encoding="utf-8")
settings = settings.replace(
    """        if (PrefsHelper.getUsername(null) != null) {
            HighScoreHandler.postScore(getApplicationContext(), false);
        }

""", "")
# Remove all exposed cheat entry points from Settings.java.
for button_id in ("gmaxbtn", "rmaxbtn", "onemaxbtn", "bmaxbtn", "omaxbtn", "lmaxbtn", "hdntestbtn", "cheatrankingbtn"):
    pattern = r"\n\s*mBinding\." + re.escape(button_id) + r"\.setOnClickListener\(v -> \{.*?\n\s*\}\);\n"
    settings, count = re.subn(pattern, "\n", settings, count=1, flags=re.S)
    if count != 1:
        raise SystemExit(f"Expected one settings action for {button_id}; found {count}.")
settings, count = re.subn(
    r"\n\s*if \(PrefsHelper\.getCheatsUsed\(\)\) \{.*?\n\s*\}\s*else\s*\{.*?\n\s*\}\n",
    "\n",
    settings,
    count=1,
    flags=re.S,
)
if count != 1:
    raise SystemExit("Could not safely remove the settings cheat status block.")
settings = settings.replace("            LeaderboardActivity.isCheatRanking = false;\n", "")
settings_path.write_text(settings, encoding="utf-8")

# Remove cheat UI, copy, warning, and hidden challenge controls from Settings.
settings_layout_path = root / "app/src/main/res/layout/activity_settings.xml"
settings_tree = ET.parse(settings_layout_path)
settings_root = settings_tree.getroot()
remove_settings_ids = {
    "textView6", "textView7", "cheatindicatorlbl", "cheatAlertSttngs",
    "cheats", "cheatrankingbtn", "resetuid", "divider3",
}
def prune_settings(node):
    for child in list(node):
        if node_id(child) in remove_settings_ids:
            node.remove(child)
        else:
            prune_settings(child)
prune_settings(settings_root)
for node in settings_root.iter():
    if node_id(node) in ("textView21", "rankingbtn"):
        node.set(ANDROID_NS + "text", "@string/my_scores")
    if node_id(node) == "gplaytxtv":
        node.set(ANDROID_NS + "textColor", "#FF2196F3")
        node.set(ANDROID_NS + "textColorLink", "#FF2196F3")
        node.set(ANDROID_NS + "autoLink", "web")
for node in settings_root.iter():
    for value in node.attrib.values():
        for removed_id in remove_settings_ids:
            if "@+id/" + removed_id in value or "@id/" + removed_id in value:
                raise SystemExit(f"Settings layout still references deleted view {removed_id}.")
settings_tree.write(settings_layout_path, encoding="utf-8", xml_declaration=True)

# Remove the unused main-screen cheat alert view.
main_layout_tree = ET.parse(layout_path)
main_layout_root = main_layout_tree.getroot()
for parent in list(main_layout_root.iter()):
    for child in list(parent):
        if node_id(child) == "cheatAlert":
            parent.remove(child)
main_layout_tree.write(layout_path, encoding="utf-8", xml_declaration=True)

# Rename the score screen and remove obsolete cheat copy from the shipped resources.
strings_tree = ET.parse(strings_path)
strings_root = strings_tree.getroot()
for item in list(strings_root):
    name = item.get("name", "")
    if name.startswith("cheat_") or name.startswith("cheatleaderboard"):
        strings_root.remove(item)
labels = {item.get("name"): item for item in strings_root.findall("string")}
if "credits" in labels:
    labels["credits"].text = "Reverse-engineering research, native game analysis, Android engineering, interface design, and development: Arash Rajabifar / Tizandish Studio."
if "goto_googleplay" in labels:
    labels["goto_googleplay"].text = "Explore my games and projects on GitHub"
if "leaderboard" in labels:
    labels["leaderboard"].text = "My Scores"
else:
    ET.SubElement(strings_root, "string", {"name": "leaderboard"}).text = "My Scores"
for name, value in (
    ("my_scores", "My Scores"),
    ("no_scores_yet", "No scores saved yet. Finish a game and your score will appear here."),
    ("pilot_art_description", "Space Cadet pilot artwork"),
):
    if name not in labels:
        ET.SubElement(strings_root, "string", {"name": name}).text = value
if "onlyhigherthan" in labels:
    labels["onlyhigherthan"].set("formatted", "false")
strings_tree.write(strings_path, encoding="utf-8", xml_declaration=True)

# Remove cheat descriptions from every shipped locale, not only the default English strings.
for locale_name in ("values-it", "values-ru", "values-zh-rTW"):
    locale_strings_path = root / "app/src/main/res" / locale_name / "strings.xml"
    if locale_strings_path.exists():
        locale_tree = ET.parse(locale_strings_path)
        locale_root = locale_tree.getroot()
        for item in list(locale_root):
            resource_name = item.get("name", "")
            if resource_name.startswith("cheat_") or resource_name.startswith("cheatleaderboard"):
                locale_root.remove(item)
        locale_tree.write(locale_strings_path, encoding="utf-8", xml_declaration=True)

# No Internet permission is required for a private on-device score history.
manifest_path = root / "app/src/main/AndroidManifest.xml"
manifest = manifest_path.read_text(encoding="utf-8")
manifest = manifest.replace('    <uses-permission android:name="android.permission.INTERNET" />\n', "")
manifest_path.write_text(manifest, encoding="utf-8")

print("Configured Space Cadet Pinball XP 1.2.5: image-backed scoreboard, expanded gameplay viewport, blue project link, local My Scores, cheat-free settings, and single-tap restart.")


# Space Cadet Pinball XP 1.2.6: two settings, complete local score entry, and the user's exact pilot artwork.
import shutil

# Upgrade the package while keeping the downstream Android application ID stable.
gradle_path = root / "app/build.gradle"
gradle = gradle_path.read_text(encoding="utf-8")
gradle = replace_once(gradle, "        versionCode 8\n", "        versionCode 9\n", "1.2.6 version code")
gradle = replace_once(gradle, '        versionName "1.2.5"\n', '        versionName "1.2.6"\n', "1.2.6 version name")
gradle_path.write_text(gradle, encoding="utf-8")

# Use the pilot/spacecraft panel cropped directly from the image supplied by the user.
source_art = Path("artwork/hud_pilot.webp")
if not source_art.is_file():
    raise SystemExit("The user's original pilot artwork is missing from artwork/hud_pilot.webp.")
hud_art = root / "app/src/main/res/drawable-nodpi/hud_pilot.webp"
hud_art.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(source_art, hud_art)
if hud_art.read_bytes()[:4] != b"RIFF" or hud_art.read_bytes()[8:12] != b"WEBP":
    raise SystemExit("The supplied pilot artwork is not a valid WebP image.")

# Resource shrinking is deliberately disabled for this build profile.
# Validate the actual generated resource and its XML reference before Gradle starts.
layout_check = root / "app/src/main/res/layout/activity_main.xml"
layout_text = layout_check.read_text(encoding="utf-8")
if "@drawable/hud_pilot" not in layout_text:
    raise SystemExit("Generated gameplay layout does not reference the supplied HUD artwork.")
if not hud_art.is_file() or hud_art.stat().st_size < 1000:
    raise SystemExit("Supplied HUD artwork is missing or unexpectedly small after installation.")

# Replace the generated splash/placeholder image with the user's original pilot artwork.
layout_path = root / "app/src/main/res/layout/activity_main.xml"
layout_tree = ET.parse(layout_path)
layout_root = layout_tree.getroot()
pilot_node = next((node for node in layout_root.iter() if node_id(node) == "pilotImage"), None)
if pilot_node is not None:
    for parent in layout_root.iter():
        if pilot_node in list(parent):
            parent.remove(pilot_node)
            break
background_images = [
    node for node in layout_root.iter()
    if node.tag.split("}")[-1] == "ImageView"
    and node.get(ANDROID_NS + "src") == "@drawable/pilot_splash"
]
if not background_images:
    raise SystemExit("The XP scoreboard image layer was not found.")
for image_node in background_images:
    image_node.set(ANDROID_NS + "src", "@drawable/hud_pilot")
    image_node.set(ANDROID_NS + "scaleType", "centerCrop")
    image_node.set(ANDROID_NS + "alpha", "0.52")
for node in layout_root.iter():
    if node_id(node) in ("bottomsheet", "bottomPlunger", "tilt_left", "tilt_right", "tilt_bottom"):
        node.set(ANDROID_NS + "visibility", "gone")
layout_tree.write(layout_path, encoding="utf-8", xml_declaration=True)

# The two visible Settings controls are Sound (global on/off) and Full screen.
settings_layout_path = root / "app/src/main/res/layout/activity_settings.xml"
settings_layout = """<?xml version="1.0" encoding="utf-8"?>
<ScrollView xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:app="http://schemas.android.com/apk/res-auto"
    xmlns:tools="http://schemas.android.com/tools"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:fillViewport="true">

    <androidx.constraintlayout.widget.ConstraintLayout
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:padding="20dp"
        tools:context=".Settings">

        <TextView
            android:id="@+id/textView16"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:text="@string/Settings"
            android:textSize="24sp"
            android:textStyle="bold"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toTopOf="parent" />

        <TextView
            android:id="@+id/soundLabel"
            android:layout_width="0dp"
            android:layout_height="wrap_content"
            android:text="@string/sound"
            android:textSize="17sp"
            app:layout_constraintBottom_toBottomOf="@+id/soundSwitch"
            app:layout_constraintEnd_toStartOf="@+id/soundSwitch"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toTopOf="@+id/soundSwitch" />

        <Switch
            android:id="@+id/soundSwitch"
            android:layout_width="wrap_content"
            android:layout_height="48dp"
            android:layout_marginTop="12dp"
            app:layout_constraintEnd_toEndOf="parent"
            app:layout_constraintTop_toBottomOf="@+id/textView16" />

        <TextView
            android:id="@+id/fullScreenLabel"
            android:layout_width="0dp"
            android:layout_height="wrap_content"
            android:text="@string/full_screen"
            android:textSize="17sp"
            app:layout_constraintBottom_toBottomOf="@+id/fullscreenSwitch"
            app:layout_constraintEnd_toStartOf="@+id/fullscreenSwitch"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toTopOf="@+id/fullscreenSwitch" />

        <Switch
            android:id="@+id/fullscreenSwitch"
            android:layout_width="wrap_content"
            android:layout_height="48dp"
            android:layout_marginTop="8dp"
            app:layout_constraintEnd_toEndOf="parent"
            app:layout_constraintTop_toBottomOf="@+id/soundSwitch" />

        <View
            android:id="@+id/settingsDivider"
            android:layout_width="0dp"
            android:layout_height="1dp"
            android:layout_marginTop="16dp"
            android:background="?android:attr/listDivider"
            app:layout_constraintEnd_toEndOf="parent"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toBottomOf="@+id/fullscreenSwitch" />

        <TextView
            android:id="@+id/textView21"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:layout_marginTop="20dp"
            android:text="@string/my_scores"
            android:textSize="20sp"
            android:textStyle="bold"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toBottomOf="@+id/settingsDivider" />

        <Button
            android:id="@+id/rankingbtn"
            style="@style/Widget.AppCompat.Button.Colored"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:layout_marginTop="8dp"
            android:text="@string/my_scores"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toBottomOf="@+id/textView21" />

        <TextView
            android:id="@+id/textView3"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:layout_marginTop="20dp"
            android:text="@string/username"
            android:textSize="17sp"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toBottomOf="@+id/rankingbtn" />

        <EditText
            android:id="@+id/inpttxtusername"
            android:layout_width="0dp"
            android:layout_height="48dp"
            android:layout_marginStart="16dp"
            android:hint="@string/username"
            android:inputType="textPersonName"
            android:maxLength="28"
            app:layout_constraintBottom_toBottomOf="@+id/textView3"
            app:layout_constraintEnd_toEndOf="parent"
            app:layout_constraintStart_toEndOf="@+id/textView3"
            app:layout_constraintTop_toTopOf="@+id/textView3" />

        <TextView
            android:id="@+id/textView2"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:layout_marginTop="14dp"
            android:text="@string/highscore"
            android:textSize="17sp"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toBottomOf="@+id/inpttxtusername" />

        <TextView
            android:id="@+id/highscoretxtv"
            android:layout_width="0dp"
            android:layout_height="wrap_content"
            android:gravity="end"
            android:textSize="17sp"
            android:textStyle="bold"
            app:layout_constraintBottom_toBottomOf="@+id/textView2"
            app:layout_constraintEnd_toEndOf="parent"
            app:layout_constraintStart_toEndOf="@+id/textView2"
            app:layout_constraintTop_toTopOf="@+id/textView2" />

        <TextView
            android:id="@+id/textView17"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:layout_marginTop="20dp"
            android:text="@string/current_ver"
            android:textSize="15sp"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toBottomOf="@+id/textView2" />

        <TextView
            android:id="@+id/verstxtv"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:textSize="15sp"
            app:layout_constraintBottom_toBottomOf="@+id/textView17"
            app:layout_constraintEnd_toEndOf="parent"
            app:layout_constraintTop_toTopOf="@+id/textView17" />

        <TextView
            android:id="@+id/gplaytxtv"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:layout_marginTop="20dp"
            android:text="@string/goto_googleplay"
            android:textColor="#FF2196F3"
            android:textColorLink="#FF2196F3"
            android:textSize="16sp"
            android:clickable="true"
            android:focusable="true"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toBottomOf="@+id/textView17" />

        <TextView
            android:id="@+id/githubtxtv"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:visibility="gone"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toBottomOf="@+id/gplaytxtv" />

        <TextView
            android:id="@+id/textView18"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:layout_marginTop="28dp"
            android:text="@string/infos"
            android:textSize="20sp"
            android:textStyle="bold"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toBottomOf="@+id/gplaytxtv" />

        <TextView
            android:id="@+id/creditsText"
            android:layout_width="0dp"
            android:layout_height="wrap_content"
            android:layout_marginTop="8dp"
            android:layout_marginBottom="20dp"
            android:text="@string/credits"
            android:textSize="14sp"
            app:layout_constraintBottom_toBottomOf="parent"
            app:layout_constraintEnd_toEndOf="parent"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toBottomOf="@+id/textView18" />

    </androidx.constraintlayout.widget.ConstraintLayout>
</ScrollView>
"""
settings_layout_path.write_text(settings_layout, encoding="utf-8")
ET.parse(settings_layout_path)

# Keep legacy preferences readable for upgrades, but present only the new two-option API.
prefs_path = root / "app/src/main/java/com/fexed/spacecadetpinball/PrefsHelper.java"
prefs = prefs_path.read_text(encoding="utf-8")
prefs = replace_once(
    prefs,
    '    private static final String KEY_MUSIC = "music";\n',
    '    private static final String KEY_MUSIC = "music";\n'
    '    private static final String KEY_SOUND = "sound";\n'
    '    private static final String KEY_FULLSCREEN = "fullscreen";\n',
    "new sound and full-screen preference keys",
)
new_pref_methods = """
    public static boolean getSound() {
        return prefs.getBoolean(KEY_SOUND, prefs.getBoolean(KEY_MUSIC, true));
    }

    public static void setSound(boolean value) {
        prefs.edit().putBoolean(KEY_SOUND, value).apply();
    }

    public static boolean getFullScreen() {
        return prefs.getBoolean(KEY_FULLSCREEN, prefs.getBoolean(KEY_FULLSCREENPLUNGER, false));
    }

    public static void setFullScreen(boolean value) {
        prefs.edit().putBoolean(KEY_FULLSCREEN, value).apply();
    }
"""
closing = prefs.rfind("\n}")
if closing < 0:
    raise SystemExit("Could not find the end of PrefsHelper.java.")
prefs = prefs[:closing] + "\n" + new_pref_methods + prefs[closing:]
prefs_path.write_text(prefs, encoding="utf-8")

# Replace the previous multi-option settings controller with a minimal, safe implementation.
settings_path = root / "app/src/main/java/com/fexed/spacecadetpinball/Settings.java"
settings_source = """package com.fexed.spacecadetpinball;

import androidx.appcompat.app.AppCompatActivity;

import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.View;

import com.fexed.spacecadetpinball.databinding.ActivitySettingsBinding;

import java.util.Locale;

public class Settings extends AppCompatActivity {
    private ActivitySettingsBinding mBinding;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        mBinding = ActivitySettingsBinding.inflate(getLayoutInflater());
        setContentView(mBinding.getRoot());

        mBinding.soundSwitch.setChecked(PrefsHelper.getSound());
        mBinding.soundSwitch.setOnCheckedChangeListener(
                (button, enabled) -> PrefsHelper.setSound(enabled));

        mBinding.fullscreenSwitch.setChecked(PrefsHelper.getFullScreen());
        mBinding.fullscreenSwitch.setOnCheckedChangeListener(
                (button, enabled) -> PrefsHelper.setFullScreen(enabled));

        mBinding.inpttxtusername.setText(PrefsHelper.getUsername("Player 1"));
        mBinding.inpttxtusername.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence s, int start, int count, int after) { }

            @Override
            public void onTextChanged(CharSequence s, int start, int before, int count) {
                PrefsHelper.setUsername(s == null ? "Player 1" : s.toString());
            }

            @Override
            public void afterTextChanged(Editable s) { }
        });

        mBinding.highscoretxtv.setText(
                String.format(Locale.US, "%,d", PrefsHelper.getHighScore()));
        mBinding.verstxtv.setText(BuildConfig.VERSION_NAME);

        mBinding.gplaytxtv.setText(R.string.goto_googleplay);
        mBinding.gplaytxtv.setTextColor(0xFF2196F3);
        mBinding.gplaytxtv.setOnClickListener(v -> {
            Intent browser = new Intent(
                    Intent.ACTION_VIEW,
                    Uri.parse("https://github.com/arashrajabifar1-tech"));
            startActivity(browser);
        });
        mBinding.githubtxtv.setVisibility(View.GONE);

        mBinding.rankingbtn.setOnClickListener(v ->
                startActivity(new Intent(this, LeaderboardActivity.class)));
    }
}
"""
if "BuildConfig.VERSION_CODE" in settings_source or "mBinding.verstxtv.setText(BuildConfig.VERSION_NAME);" not in settings_source:
    raise SystemExit("Settings must display only the version name, without the numeric version code.")
settings_path.write_text(settings_source, encoding="utf-8")

# Mute/unmute the native game audio and music with one Sound switch.
main_path = root / "app/src/main/java/com/fexed/spacecadetpinball/MainActivity.java"
activity = main_path.read_text(encoding="utf-8")
activity = replace_once(
    activity,
    "import android.annotation.SuppressLint;\n",
    "import android.annotation.SuppressLint;\nimport android.app.AlertDialog;\nimport android.text.InputFilter;\nimport android.widget.EditText;\n",
    "score-name dialog imports",
)
activity = activity.replace("PrefsHelper.getMusic()", "PrefsHelper.getSound()")
activity = activity.replace(
    "setVolume(PrefsHelper.getVolume());",
    "setVolume(PrefsHelper.getSound() ? 100 : 0);",
)
activity = activity.replace(
    "PrefsHelper.getVolume()/(float) 100",
    "(PrefsHelper.getSound() ? 1f : 0f)",
)
activity = activity.replace(
    "PrefsHelper.getVolume() / (float) 100",
    "(PrefsHelper.getSound() ? 1f : 0f)",
)
old_fullscreen = """    private void setFullscreen() {
        int ui_Options = View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY;
        getWindow().getDecorView().setSystemUiVisibility(ui_Options);
    }"""
new_fullscreen = """    private void setFullscreen() {
        if (PrefsHelper.getFullScreen()) {
            int uiOptions = View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                    | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                    | View.SYSTEM_UI_FLAG_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY;
            getWindow().getDecorView().setSystemUiVisibility(uiOptions);
        } else {
            getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_VISIBLE);
        }
    }"""
activity = replace_once(activity, old_fullscreen, new_fullscreen, "make Full screen switch control system bars")

old_plunger_callback = """        public void onBallInPlungerChanged(boolean isBallInPlunger) {
            if (PrefsHelper.getFullScreenPlunger()) {
                runOnUiThread(() -> mBinding.plunger.setVisibility(isBallInPlunger ? View.VISIBLE : View.INVISIBLE));
                if (isBallInPlunger) {
                    plungerTimer = new Handler(Looper.getMainLooper());
                    plungerTimer.postDelayed(() -> runOnUiThread(() -> {
                        if (PrefsHelper.getPlungerPopup()) {
                            Toast.makeText(getContext(), R.string.plungerhint, Toast.LENGTH_LONG).show();
                        }
                        mBinding.plunger.setVisibility(View.VISIBLE);
                    }), 3000);
                } else {
                    if (plungerTimer != null) {
                        plungerTimer.removeCallbacksAndMessages(null);
                        plungerTimer = null;
                    }
                }
            } else {
                runOnUiThread(() -> bottomSheetBehavior.setState(BottomSheetBehavior.STATE_EXPANDED));
            }
        }"""
new_plunger_callback = """        public void onBallInPlungerChanged(boolean isBallInPlunger) {
            runOnUiThread(() -> mBinding.plunger.setVisibility(
                    isBallInPlunger ? View.VISIBLE : View.INVISIBLE));
            if (!isBallInPlunger && plungerTimer != null) {
                plungerTimer.removeCallbacksAndMessages(null);
                plungerTimer = null;
            }
        }"""
activity = replace_once(activity, old_plunger_callback, new_plunger_callback, "remove bottom plunger and popup behavior")

old_configure_plunger = """    private void configurePlunger() {
        if (PrefsHelper.getShouldShowBottomPlunger()) {
            PrefsHelper.setShouldShowBottomPlunger(false);
            bottomSheetBehavior.setState(BottomSheetBehavior.STATE_EXPANDED);
            mBinding.plunger.setVisibility(View.INVISIBLE);
        }
    }"""
new_configure_plunger = """    private void configurePlunger() {
        if (bottomSheetBehavior != null) {
            bottomSheetBehavior.setState(BottomSheetBehavior.STATE_HIDDEN);
        }
        mBinding.bottomsheet.setVisibility(View.GONE);
        mBinding.bottomPlunger.setVisibility(View.GONE);
        mBinding.plunger.setVisibility(View.INVISIBLE);
    }"""
activity = replace_once(activity, old_configure_plunger, new_configure_plunger, "keep every bottom overlay hidden")

# Replace the automatic silent save with a one-time name-entry dialog after Game Over.
old_round_fields = """    private int currentScore = 0;
    private boolean roundStarted = false;
    private boolean roundScoreSaved = false;
"""
if old_round_fields not in activity:
    raise SystemExit("The 1.2.5 per-round score fields were not found.")
old_state_block = """            if (state == GameState.RUNNING) {
                roundStarted = true;
                roundScoreSaved = false;
                currentScore = 0;
            }

            if (state == GameState.FINISHED && roundStarted && !roundScoreSaved) {
                roundScoreSaved = true;
                final int finishedScore = currentScore;
                String playerName = PrefsHelper.getUsername("Player 1");
                if (playerName == null || playerName.trim().isEmpty()) playerName = "Player 1";
                final String finishedPlayerName = playerName.trim();
                runOnUiThread(() -> MyScoresStore.record(MainActivity.this, finishedPlayerName, finishedScore));
            }"""
new_state_block = """            if (state == GameState.RUNNING && !roundStarted) {
                roundStarted = true;
                roundScoreSaved = false;
                currentScore = 0;
            }

            if (state == GameState.FINISHED && roundStarted && !roundScoreSaved) {
                roundScoreSaved = true;
                roundStarted = false;
                final int finishedScore = Math.max(0, currentScore);
                runOnUiThread(() -> showScoreNameDialog(finishedScore));
            }"""
activity = replace_once(activity, old_state_block, new_state_block, "ask for a player name after each completed game")
dialog_methods = """    private void showScoreNameDialog(final int score) {
        final EditText nameInput = new EditText(this);
        nameInput.setSingleLine(true);
        nameInput.setHint(R.string.username);
        nameInput.setFilters(new InputFilter[]{new InputFilter.LengthFilter(28)});
        String previousName = PrefsHelper.getUsername("Player 1");
        if (previousName != null) nameInput.setText(previousName);
        nameInput.setSelection(nameInput.getText().length());

        new AlertDialog.Builder(this)
                .setTitle(R.string.score_dialog_title)
                .setMessage(getString(R.string.score_dialog_message, score))
                .setView(nameInput)
                .setCancelable(false)
                .setPositiveButton(android.R.string.ok,
                        (dialog, which) -> saveCompletedScore(score, nameInput.getText().toString()))
                .setNegativeButton(android.R.string.cancel,
                        (dialog, which) -> saveCompletedScore(score, PrefsHelper.getUsername("Player 1")))
                .show();
    }

    private void saveCompletedScore(int score, String rawName) {
        String playerName = rawName == null ? "" : rawName.trim();
        if (playerName.isEmpty()) playerName = "Player 1";
        if (playerName.length() > 28) playerName = playerName.substring(0, 28);
        PrefsHelper.setUsername(playerName);
        MyScoresStore.record(this, playerName, Math.max(0, score));
        if (mBinding != null) mBinding.playerLabel.setText(playerName);
    }

"""
activity = replace_once(
    activity,
    "    private native void initNative(String dataPath);\n",
    dialog_methods + "    private native void initNative(String dataPath);\n",
    "insert the Game Over score-name dialog",
)
main_path.write_text(activity, encoding="utf-8")

# Set the score dialog and new settings labels; retire obsolete option labels from resources.
strings_path = root / "app/src/main/res/values/strings.xml"
strings_tree = ET.parse(strings_path)
strings_root = strings_tree.getroot()
remove_names = {
    "tiltbuttons", "customfonts", "plungerpopup", "remainingballssettings",
    "volume", "fullscreenplunger", "music", "plungerhint",
}
for item in list(strings_root):
    if item.get("name", "") in remove_names:
        strings_root.remove(item)
labels = {item.get("name"): item for item in strings_root.findall("string")}
def set_string(name, value):
    if name in labels:
        labels[name].text = value
    else:
        labels[name] = ET.SubElement(strings_root, "string", {"name": name})
        labels[name].text = value

set_string("leaderboard", "My Scores")
set_string("my_scores", "My Scores")
set_string("sound", "Sound")
set_string("full_screen", "Full screen")
set_string("score_dialog_title", "Game over")
set_string("score_dialog_message", "Your score: %1$d\nEnter your name to save this result.")
set_string("no_scores_yet", "No scores saved yet. Finish a game and your results will appear here.")
set_string("credits", "Reverse-engineering research, native game analysis, Android engineering, interface design, and development: Arash Rajabifar / Tizandish Studio.")
set_string("goto_googleplay", "Explore my games and projects on GitHub")
if "onlyhigherthan" in labels:
    labels["onlyhigherthan"].set("formatted", "false")
strings_tree.write(strings_path, encoding="utf-8", xml_declaration=True)

print("Configured Space Cadet Pinball XP 1.2.6: Sound and Full screen only, no bottom overlay, user-supplied pilot artwork, and a name prompt for every saved score.")

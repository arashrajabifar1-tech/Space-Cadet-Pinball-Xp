#!/usr/bin/env python3
"""Apply the compact, branded Android build profile to the pinned upstream port."""
from pathlib import Path
import sys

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
gradle = replace_once(gradle, "        versionCode 13\n", "        versionCode 1\n", "version code")
gradle = replace_once(gradle, '        versionName "2.5"\n', '        versionName "1.0.0"\n', "version name")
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
if "FirebaseAnalytics" in activity or "firebaseAnalytics" in activity or "gamesInSession" in activity:
    raise SystemExit("Firebase analytics references remain in MainActivity")
activity_path.write_text(activity, encoding="utf-8")

# This release uses the repository's own source of truth; polling the upstream author's releases is obsolete.
settings_path = root / "app/src/main/java/com/fexed/spacecadetpinball/Settings.java"
settings = settings_path.read_text(encoding="utf-8")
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
strings_path.write_text(strings, encoding="utf-8")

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

print("Configured Space Cadet Pinball XP Lite 1.0.0: ARM64 only, R8/resource shrinking, no Firebase telemetry or upstream release polling.")

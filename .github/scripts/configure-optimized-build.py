#!/usr/bin/env python3
"""Create a reproducible optimized Android build config inside the checked-out submodule."""
from pathlib import Path
import subprocess
import sys

if len(sys.argv) != 2 or sys.argv[1] not in {"arm64", "universal"}:
    raise SystemExit("Usage: configure-optimized-build.py arm64|universal")

mode = sys.argv[1]
root = Path("vendor/android-port")
gradle_file = root / "app/build.gradle"
rules_file = root / "app/proguard-rules.pro"

baseline = subprocess.check_output(
    ["git", "show", "HEAD:app/build.gradle"], cwd=root, text=True
)
text = baseline

# This dependency belongs to test code, not the shipped application.
test_dependency = "    implementation 'androidx.test:core:1.5.0'\n"
if test_dependency not in text:
    raise SystemExit("Expected test-only dependency not found; refusing unsafe Gradle edit")
text = text.replace(test_dependency, "")

# Limit only the phone-specific build to ARM64. Universal remains multi-ABI.
if mode == "arm64":
    anchor = "        testInstrumentationRunner \"androidx.test.runner.AndroidJUnitRunner\"\n"
    if text.count(anchor) != 1:
        raise SystemExit("Could not uniquely locate defaultConfig insertion point")
    text = text.replace(
        anchor,
        anchor + "        ndk { abiFilters 'arm64-v8a' }\n",
        1,
    )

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
if text.count(old_release) != 1:
    raise SystemExit("Could not uniquely locate release buildType; refusing unsafe Gradle edit")
text = text.replace(old_release, new_release, 1)
gradle_file.write_text(text, encoding="utf-8")

rules = rules_file.read_text(encoding="utf-8")
keep = """
# JNI entry points are looked up by name from the native game engine.
-keep class com.fexed.spacecadetpinball.JNIEntryPoint { *; }
# SDL's Java classes are referenced by the native SDL runtime.
-keep class org.libsdl.app.** { *; }
-keepclasseswithmembernames class * {
    native <methods>;
}
"""
if "JNI entry points are looked up by name" not in rules:
    rules_file.write_text(rules.rstrip() + "\n" + keep, encoding="utf-8")

print(f"Configured optimized {mode} Release build; test-only dependency excluded.")

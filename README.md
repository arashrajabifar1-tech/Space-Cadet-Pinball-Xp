# Space Cadet Pinball XP Lite

A compact, ARM64-focused Android edition of the classic **3D Pinball for Windows – Space Cadet**.

This repository is a standalone downstream Android project, not a GitHub fork of the upstream repository. It keeps the Android port as a pinned Git submodule so the code lineage, licenses, and upstream notices remain auditable. The project does **not** claim to be a clean-room remake or the original owner of the game engine or Windows game data.

## What this edition changes

- Keeps the original Space Cadet table, game logic, collision/physics code, MIDI theme, and sound effects.
- Targets ARM64 devices only for a smaller phone-focused APK.
- Removes the optional 21 MB MP3 soundtrack while retaining the original MIDI music and WAV effects.
- Removes Firebase Analytics and its Google Services build plugin; no gameplay telemetry SDK is packaged.
- Removes automatic polling of the upstream developer's GitHub releases.
- Retains the online community leaderboard, local high scores, touch controls, plunger controls, and tilt controls.
- Uses its own Android application ID: `com.tizandish.spacecadetxp`.
- Adds a distinct launcher name and credits the compact Android integration to Tizandish Studio while preserving upstream authorship notices.

## Online leaderboard status

The legacy leaderboard read endpoint was checked live and returned existing records. The app's leaderboard is therefore retained and labelled as a **Community Leaderboard**.

Important limitations:
- The endpoint belongs to the upstream Android project and uses its legacy `/dev/ranks/` service; it is not a server operated by this repository.
- The full-list endpoint returned a response of about 6.1 MB. A `limit=10` query did not reduce the response, so opening the board can be slower on mobile data. The compact build parses this response on a background thread and allows up to 45 seconds for the global list and 10 seconds for a single-player lookup.
- The single-player read endpoint responded successfully. A score POST was deliberately not sent during verification because it would create or change a real shared leaderboard record.
- The app submits a score and the chosen username to that shared service when the upstream score-upload flow runs. Do not enter sensitive personal information as a username.

## Build locally

Requirements: Java 17, Android SDK, CMake 3.22.1, and Android NDK 23.1.7779620.

```bash
git clone --recurse-submodules https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp.git
cd Space-Cadet-Pinball-Xp
python3 .github/scripts/remove-background-music.py
python3 .github/scripts/configure-optimized-build.py arm64
cd vendor/android-port
./gradlew --no-daemon clean assembleRelease
```

The APK is written to:

`vendor/android-port/app/build/outputs/apk/release/app-release.apk`

GitHub Actions builds and structurally verifies the APK, but does not publish a downloadable binary artifact. The Android submodule contains Windows game data whose redistribution rights are separate from the open-source engine/port licenses. A public binary release should wait until the data can be supplied by each player from a lawfully owned copy or otherwise cleared for redistribution.

## Upstream code and attribution

- Reverse-engineered game engine: [k4zmu2a/SpaceCadetPinball](https://github.com/k4zmu2a/SpaceCadetPinball)
- Original Android port: [iscle/SpaceCadetPinball](https://github.com/iscle/SpaceCadetPinball)
- Android port lineage used by this project: [fexed/Pinball-on-Android](https://github.com/fexed/Pinball-on-Android)
- Current pinned Android submodule: `vendor/android-port`

Keep the upstream MIT license and all copyright notices intact. The original Windows game graphics, fonts, music, sound effects, and table data are not automatically covered by those source-code licenses. See [LICENSES/UPSTREAM-NOTICES.md](LICENSES/UPSTREAM-NOTICES.md).

## Project identity

This repository owns the downstream Android build configuration, compact profile, branding, verification scripts, and release engineering. It does not claim authorship of the original game, reverse-engineered engine, or upstream Android port.

# Space Cadet Pinball XP Lite — 1.2.4

A compact, ARM64-focused Android edition of the classic **3D Pinball for Windows – Space Cadet**.

This is a downstream Android project, not a clean-room remake or a claim of ownership over the original game engine or Windows game data. The Android port remains a pinned Git submodule so code lineage, upstream licences, and notices remain traceable.

## Version 1.2.4

- Replaces the text-heavy Android overlay with an XP-style scoreboard showing the selected player, live score, saved high score, and remaining balls, alongside the original pilot artwork.
- Moves the native game viewport below a dedicated HUD strip and keeps the gameplay touch region aligned below the scoreboard.
- Replaces the online and cheat leaderboards with a local My Scores history that saves every completed game with its player name and timestamp. Removes cheat controls and cheat descriptions from Settings.
- Makes Restart begin a new game immediately on a single tap, while preserving the original native game-over sound dispatch and light-show sequence.


- Replaces purple/pink Android accent colors with a green palette for Material buttons and custom-font score/HUD text.
- Enables **Remaining balls** by default on fresh installs, showing **3 → 2 → 1**.
- Preserves the upstream native ball-drain and Game Over logic; the final ball is handled by the original engine.
- Changes the top “other apps” link to [Arash Rajabifar’s GitHub profile](https://github.com/arashrajabifar1-tech).
- Removes the in-app other-version link and disables automatic polling of upstream releases.
- Updates the gameplay instructions and credits the downstream reverse-engineering study and Android customization to **Arash Rajabifar**, while retaining original engine and Android-port attributions.
- Retains the ARM64-only profile, R8 code shrinking, resource shrinking, optional MP3 removal, and original MIDI/WAV game audio.
- Keeps Firebase Analytics out of the application.

## XP-style scoreboard and game-over sequence

The Android HUD is a live view of native game state, not a static screenshot. Score updates come from the native score callback, the high score is read from local preferences, and the ball counter uses the native remaining-balls callback. The pilot artwork and XP score panel sit in a dedicated top strip; the native game viewport and touch area begin underneath it. The old mission/status text overlays are hidden. The original engine dispatches its game-over WAV through `loader::play_sound(SoundIndex2)` and starts its built-in light show through `LightGroup->Message(29, 1.4f)`; both are checked before building.

## Gameplay and remaining balls

The upstream engine starts with three balls. When a ball drains, its native BallDrainControl path decreases the count. The Android build enables the existing remaining-balls preference by default, so the HUD reports remaining lives instead of the ordinal ball number. The native final-ball condition and Game Over transition are preserved rather than rewritten.

A source-level regression check runs before compilation. GitHub Actions then builds the APK and checks ZIP integrity, essential game data, native ARM64 libraries, retained sound effects, and absence of optional MP3 and Firebase code.

## My Scores

The former Community Leaderboard and cheat leaderboard have been replaced with **My Scores**. Each completed game is saved on the device with the player name selected in Settings, the final score, and the date/time. The history is sorted by score and keeps the 100 most recent completed games. Changing the player name does not rewrite older records. Scores remain private to this installation and are not uploaded to an online service.

## Build locally

Requirements: Java 17, Android SDK, CMake 3.22.1, and Android NDK 23.1.7779620.

    git clone --recurse-submodules https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp.git
    cd Space-Cadet-Pinball-Xp
    python3 .github/scripts/remove-background-music.py
    python3 .github/scripts/configure-optimized-build.py arm64
    python3 .github/scripts/verify-game-flow.py
    cd vendor/android-port
    ./gradlew --no-daemon clean assembleRelease

The APK is written to:

    vendor/android-port/app/build/outputs/apk/release/app-release.apk

GitHub Actions uploads the APK and SHA-256 checksum as a workflow artifact and publishes the installable APK as a public GitHub Release asset.

## Size and packaging

The repository avoids duplicating the Android port by storing it as a pinned submodule. The APK is a different deliverable from the Windows EXE: Android needs ARM64 native libraries and Android runtime integration in addition to game data. The build already removes the optional 21 MB MP3, targets only arm64-v8a, and enables code/resource shrinking. The Windows EXE's approximately 1.40 MB size is not a realistic APK target; essential game data, native libraries, and sound effects are not removed just to force an artificial size match.

## Upstream code and attribution

- Reverse-engineered game engine: [k4zmu2a/SpaceCadetPinball](https://github.com/k4zmu2a/SpaceCadetPinball)
- Original Android port: [iscle/SpaceCadetPinball](https://github.com/iscle/SpaceCadetPinball)
- Android port lineage: [fexed/Pinball-on-Android](https://github.com/fexed/Pinball-on-Android)
- Downstream reverse-engineering study, Android customization, compact build profile, and verification integration: **Arash Rajabifar**
- Current pinned submodule: vendor/android-port

The original engine's reverse-engineering credit and upstream copyright notices remain intact. Keep the upstream MIT licence and notices. Original Windows game graphics, fonts, music, sound effects, and table data are not automatically covered by those source-code licences. See LICENSES/UPSTREAM-NOTICES.md and LICENSE-TIZANDISH.md.

## Project identity

This repository owns its downstream Android build configuration, branding, optimization and verification scripts, documentation, and release engineering. It does not claim authorship of the original game, original reverse-engineered engine, or upstream Android port.

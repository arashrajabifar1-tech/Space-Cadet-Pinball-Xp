# Space Cadet Pinball XP

A compact, independently customized **Android ARM64** edition of the classic 3D Space Cadet pinball game, maintained by **Arash Rajabifar / Tizandish Studio**.

[فارسی](README.fa.md) · [Latest release](https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp/releases/latest) · [Source & issues](https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp)

![Platform](https://img.shields.io/badge/platform-Android%20ARM64-3DDC84?logo=android&logoColor=white)
![Release](https://img.shields.io/badge/release-v1.2.6-blue)
![Engine](https://img.shields.io/badge/engine-C%2B%2B%20%2B%20SDL-informational)

## Download

**Current public release: [v1.2.6](https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp/releases/tag/v1.2.6)**

- [Download the APK (ARM64)](https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp/releases/download/v1.2.6/app-release.apk)
- [View release notes and checksum](https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp/releases/tag/v1.2.6)

APK size: **5,114,091 bytes (about 4.88 MiB)**  
SHA-256: `fab17295a5c5330abcfcdb77d954777f010b8f4879ca1e5f10908fb8f37a90d6`

This package targets **64-bit ARM Android devices**. The APK is currently signed with the Android debug signing configuration for direct installation; a production Play Store signing key has not been configured.

## What makes this edition different?

- The original native Space Cadet table and three-ball game flow are retained.
- A compact scoreboard displays the player, live score, best score, and remaining balls.
- Each completed game can be saved to the on-device **My Scores** history, with results sorted from highest to lowest.
- Settings are intentionally reduced to **Sound** and **Full screen**.
- Legacy cheat controls and unrelated settings are removed from the shipped interface.
- The build removes Firebase Analytics and the app's Internet permission; personal scores stay on the device and are not submitted to an online leaderboard.
- The Android package and preferences use the downstream application identity `com.tizandish.spacecadetxp`.

The scoreboard reuses the original game's splash artwork from the upstream source assets. It is not a newly commissioned or user-supplied character image.

## Source and build design

This repository is a traceable downstream Android customization, **not a claim that the original game engine or Windows game assets were created by Tizandish Studio**.

- `vendor/android-port/` is the Android port maintained upstream by [fexed/Pinball-on-Android](https://github.com/fexed/Pinball-on-Android), included as a Git submodule.
- The native C++ game engine is retained inside that Android port.
- `.github/scripts/configure-optimized-build.py` applies the Tizandish-specific Android, interface, and packaging changes to the pinned submodule checkout.
- `.github/scripts/verify-game-flow.py` checks key source and UI invariants.
- `.github/scripts/verify-apk.py` checks the built APK archive, game assets, native libraries, ABI, and absence of Firebase code.

Start with [the architecture notes](docs/ARCHITECTURE.md) and [the build and test guide](docs/BUILD_AND_TEST.md).

## Verification status

The v1.2.6 GitHub Actions run completed successfully, including source-flow checks, the ARM64 release build, APK integrity checks, and publication:

[Open the successful build run](https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp/actions/runs/51208057127)

These are automated source/build/package checks. **A physical-device installation and gameplay test has not yet been recorded**, so device-specific behavior should not be described as fully certified.

## Credits and licensing

The Android port and reverse-engineered engine retain their upstream MIT notices. Original downstream branding, integration, build automation, and documentation are covered by [LICENSE-TIZANDISH.md](LICENSE-TIZANDISH.md). Original Windows game data is separate from the source-code licenses; see [LICENSES/UPSTREAM-NOTICES.md](LICENSES/UPSTREAM-NOTICES.md) for the recorded permission statement and required distinctions.

The Tizandish notice does not replace upstream licenses or grant rights to third-party game assets. Please read the notices before redistributing any part of this repository.

## Project links

- [All releases](https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp/releases)
- [GitHub profile](https://github.com/arashrajabifar1-tech)
- [Tizandish Studio on Telegram](https://t.me/Tizandish_studio)
- [Report a bug or suggest an improvement](https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp/issues)

For the next Android engineering steps, see the [roadmap](docs/ROADMAP.md).

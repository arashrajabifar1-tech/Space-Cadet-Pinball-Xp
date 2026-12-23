# Space Cadet Pinball XP — 1.2.9

An independently customized Android edition engineered by **Arash Rajabifar** and **Tizandish Studio**.

## Engineering and development

This edition is the result of reverse-engineering research, native game analysis, Android integration, interface engineering, gameplay-state integration, local score storage, Android resource shrinking, byte-preserving audio compression, build optimization, and automated release verification.

The Android interface keeps only two gameplay preferences: **Sound** (all game audio on/off) and **Full screen**. The lower-screen text and plunger sheet are hidden. The scoreboard uses the pilot-in-spacecraft image supplied for this project. After every completed game, a small name-entry dialog saves the result to local **My Scores**; the complete saved history is shown with the highest result first, while the best score remains visible on the HUD.

## Project ownership

All original downstream materials created for this edition by Arash Rajabifar and Tizandish Studio—including project branding, custom Android interface work, integration code, build and verification automation, and documentation—are reserved to their respective author and studio. Reuse, redistribution, relicensing, or commercial exploitation of those original downstream materials requires prior written permission.

Components and assets not created by Tizandish Studio remain subject to the separate permissions and notices applicable to them. Required third-party license notices are preserved in LICENSES/UPSTREAM-NOTICES.md and in the included Android-port source. The project-specific license does not transfer ownership of any third-party material.

## Build and verification

The 1.2.9 build uses a separate Android application ID so it can be installed alongside the earlier 1.2.8 debug-signed package without uninstalling it or discarding that app's local score history. GitHub-hosted debug signing keys are temporary; a persistent private release keystore must be configured before future releases can update this installation in place.

The reproducible Android ARM64 build is automated with GitHub Actions. The pipeline validates the customized source and Android XML, verifies both Settings switches and the score-entry flow, builds the release APK, checks archive integrity and required game assets, verifies the ARM64 native libraries, and publishes the checksum with the release.

Source-level verification:

    python3 .github/scripts/configure-optimized-build.py arm64
    python3 .github/scripts/prune-unused-assets.py
    python3 .github/scripts/compress-audio-assets.py
    python3 -m pip install Pillow
    python3 .github/scripts/compress-images-lossless.py
    python3 .github/scripts/verify-game-flow.py

The 60 WAV sound effects and two MIDI themes are stored losslessly compressed in the APK and extracted under their original filenames on first launch. Lossy Opus transcoding was evaluated against the current short, mono, 8-bit/11.025 kHz effects and rejected because the quality/size trade-off did not justify adding a new native decoder. Eligible PNG resources are converted to lossless WebP only when decoded RGBA pixels match exactly and the result is smaller. Android Nine-patch resources and images with unhandled metadata are left unchanged. The unused `table.bmp` reference diagram is omitted from the packaged APK only after a source-wide audit finds no literal references; the upstream source remains intact. The release build also enables Android resource shrinking; verification requires preserved SHA-256 digests for every audio asset and an APK at least 60 KB smaller than 1.2.8.

The installable Android package is produced at:

    vendor/android-port/app/build/outputs/apk/release/app-release.apk

## Release

Official releases and project source:

- https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp/releases
- https://github.com/arashrajabifar1-tech
- https://t.me/Tizandish_studio

See LICENSE-TIZANDISH.md for the project-specific ownership terms and LICENSES/UPSTREAM-NOTICES.md for required notices.

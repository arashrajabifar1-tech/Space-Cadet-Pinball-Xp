# Space Cadet Pinball XP — 1.2.5

An independently customized Android edition engineered by **Arash Rajabifar** and **Tizandish Studio**.

## Engineering and development

This edition is the result of reverse-engineering research, native game analysis, Android integration, interface engineering, gameplay-state integration, local score storage, build optimization, and automated release verification.

The Android interface includes a live score and remaining-ball display, original pilot artwork layered behind the scoreboard, a larger gameplay viewport, local **My Scores**, and direct links to other Tizandish projects.

## Project ownership

All original downstream materials created for this edition by Arash Rajabifar and Tizandish Studio—including project branding, custom Android interface work, integration code, build and verification automation, and documentation—are reserved to their respective author and studio. Reuse, redistribution, relicensing, or commercial exploitation of those original downstream materials requires prior written permission.

Components and assets not created by Tizandish Studio remain subject to the separate permissions and notices applicable to them. Required third-party license notices are preserved in `LICENSES/UPSTREAM-NOTICES.md` and in the included Android-port source. The project-specific license does not transfer ownership of any third-party material.

## Build and verification

The reproducible Android ARM64 build is automated with GitHub Actions. The pipeline validates the customized source and Android XML, builds the release APK, checks archive integrity and essential runtime assets, verifies the ARM64 native libraries, and publishes the checksum with the release.

Source-level verification:

    python3 .github/scripts/configure-optimized-build.py arm64
    python3 .github/scripts/verify-game-flow.py

The installable Android package is produced at:

    vendor/android-port/app/build/outputs/apk/release/app-release.apk

## Release

Official releases and project source:

- https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp/releases
- https://github.com/arashrajabifar1-tech
- https://t.me/Tizandish_studio

See `LICENSE-TIZANDISH.md` for the project-specific ownership terms and `LICENSES/UPSTREAM-NOTICES.md` for required notices.

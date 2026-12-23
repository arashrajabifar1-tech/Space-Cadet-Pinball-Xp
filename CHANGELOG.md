# Changelog

Changes are listed for the downstream Android edition. Upstream engine and Android-port changes remain credited to their original maintainers.

## [1.2.6] — 2026-12-23

- Reduced Settings to **Sound** and **Full screen**.
- Added a name-entry step for completed games and saved results to the local **My Scores** history.
- Kept the local score history bounded to the latest 100 entries and sorted the displayed list by score, highest first.
- Kept the best score visible in the game HUD and the selected player name editable in Settings.
- Removed visible cheat controls and their related Settings UI.
- Kept the original three-ball game flow and native Game Over transition.
- Removed the app's Internet permission and Firebase Analytics dependencies from the compact build.
- Pinned the Android package to ARM64 and retained the original game's required data and sound effects.
- Automated source-level regression checks, APK archive validation, native ABI checks, and checksum reporting.

### Package details

- Android version name: `1.2.6`
- Android version code: `9`
- Application ID: `com.tizandish.spacecadetxp`
- Native ABI: `arm64-v8a`
- APK size: `5,114,091` bytes
- SHA-256: `fab17295a5c5330abcfcdb77d954777f010b8f4879ca1e5f10908fb8f37a90d6`

### Verification scope

The published GitHub Actions run passed the repository's source checks, ARM64 build, APK archive checks, and release publication. No physical-device test is claimed by this record.

# Android build and test guide

## Toolchain

The current pipeline uses:

- JDK 17
- Android compile SDK 33
- Android Gradle Plugin 7.2.2
- Gradle wrapper 7.3.3
- Android NDK 21.4.7075529
- CMake 3.22.1
- ARM64 ABI: `arm64-v8a`

The versions above reflect the checked-in downstream build configuration and the successful v1.2.6 workflow.

## Clone the repository with its Android source

```bash
git clone --recurse-submodules https://github.com/arashrajabifar1-tech/Space-Cadet-Pinball-Xp.git
cd Space-Cadet-Pinball-Xp
git submodule update --init --recursive
```

If the submodule has already been materialized and you need to restore its exact recorded revision, first ensure you have no uncommitted work inside it, then run:

```bash
git submodule update --init --recursive --force
```

The force option resets the submodule checkout to the revision recorded by the root repository. It can discard local edits inside that submodule.

## Apply the XP integration

Run this from the root of the repository, against a clean checkout of the pinned Android submodule:

```bash
python3 .github/scripts/configure-optimized-build.py arm64
python3 .github/scripts/verify-game-flow.py
```

The configuration script expects the upstream source layout and exact patch anchors. It intentionally stops when an expected source fragment is missing or ambiguous. It is not designed to be run repeatedly on an already-patched working tree; restore the recorded submodule revision before reapplying it.

## Build the APK

From the repository root:

```bash
cd vendor/android-port
./gradlew --no-daemon :app:assembleRelease
```

On Windows, use `gradlew.bat --no-daemon :app:assembleRelease`.

The output is:

```text
vendor/android-port/app/build/outputs/apk/release/app-release.apk
```

## Verify the APK

Return to the root of the repository and run:

```bash
python3 .github/scripts/verify-apk.py vendor/android-port/app/build/outputs/apk/release/app-release.apk arm64
```

The verifier checks ZIP integrity, required game-data files, retained WAV effects, absence of the optional MP3 and Firebase code, and that the native library set contains only `arm64-v8a` with the SpaceCadetPinball engine.

## Signing and distribution

The current Gradle release build explicitly uses `signingConfigs.debug`. This produces an installable test/distribution APK but is **not** a production signing configuration for Google Play. Do not publish a Play Store build until a private production keystore and protected CI secrets are configured.

## What CI currently verifies

The successful v1.2.6 GitHub Actions run performed source/UI regression checks, built the optimized APK, verified the archive and essential game assets, checked the ARM64 native libraries, reported the package size and checksum, uploaded the APK, and published the GitHub release.

These automated checks do not replace:
- installing the APK on a physical ARM64 Android device;
- testing orientation, audio, pause/restart, and repeated Game Over cycles on-device;
- testing an upgrade from a previous installed version;
- verifying behavior across different Android vendors and screen densities.

Do not report those device tests as passed until they have actually been run.

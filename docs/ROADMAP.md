# Android roadmap

This roadmap describes possible next engineering steps. It is not a promise of release dates.

## 1. Strengthen reproducibility

- Keep the upstream Android-port revision explicit and review upstream changes before updating it.
- Expand source regression checks around lifecycle, HUD layout, local score persistence, and native callbacks.
- Keep generated build products and caches out of the source tree.

## 2. Add device-level coverage

- Test on a real ARM64 phone at multiple screen densities.
- Verify pause/resume, single-tap restart, fullscreen toggling, sound toggling, orientation changes, and repeated completed games.
- Test local My Scores after app restarts and upgrades.

## 3. Improve release engineering

- Add production signing only after a private keystore and protected CI secrets are configured.
- Record the Android device/OS test matrix with each public release.
- Keep APK size, ABI contents, and SHA-256 verification attached to release artifacts.

## 4. Improve maintainability

- Gradually reduce fragile text-based patching by extracting stable downstream integration points where upstream architecture permits.
- Keep upstream code, downstream code, and separately permissioned game data clearly distinguished.
- Add focused automated tests for local score history parsing, bounds, sorting, and invalid stored data.

## Current limitations

- The public APK is ARM64-only.
- My Scores is stored locally and does not synchronize between devices.
- The current release uses debug signing and is not Play Store-ready.
- A physical-device test report has not yet been recorded.

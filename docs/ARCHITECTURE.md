# Architecture

## Scope

Space Cadet Pinball XP is a downstream Android edition built on a pinned Android port and a native C++ game engine. The project keeps the upstream engine and port credited while applying the XP-specific Android integration through scripts stored in this repository.

## Layers

1. **Native game engine** — The Space Cadet engine sources are included through the upstream Android-port submodule. The original three-ball rules, ball-drain logic, Game Over state, sound dispatch, and light-show behavior remain part of the native game.
2. **Android runtime** — The upstream Android project uses SDL to host the native game. Java code bridges Android lifecycle, input, audio, HUD, Settings, and native game callbacks.
3. **XP interface integration** — The configuration script adjusts the Android layout, HUD, fullscreen behavior, sound switch, restart control, player label, and score display.
4. **Local score layer** — `MyScoresStore` stores completed-game entries as JSON in Android SharedPreferences. Each entry contains a player name, score, and timestamp. Names are trimmed and limited to 28 characters, scores are clamped to zero or above, and the history is capped at 100 entries.
5. **Build and verification** — Python scripts apply the downstream delta and verify source/UI invariants and the produced APK. GitHub Actions performs the Android build and release steps.

## Data flow

- The native engine emits game-state and score callbacks.
- The Android integration tracks a single active round and saves its result once after the native Game Over state.
- The name-entry dialog stores the chosen name with the completed score.
- The My Scores screen reads the local history and uses the existing adapter to sort results from highest to lowest.
- The separate high-score value remains available in the HUD and Settings.

Scores are local to the installed application. There is no cloud synchronization or online leaderboard in this edition.

## Source-of-truth model

The root repository tracks `vendor/android-port` as a Git submodule. Its checked-out files are not ordinary files owned by the root repository. The canonical downstream changes are therefore represented by `.github/scripts/configure-optimized-build.py`, which transforms the pinned upstream checkout during the build.

Do not treat uncommitted edits inside the materialized submodule as saved root-repository source. To modify upstream-owned files permanently, use a properly licensed fork/commit and update the submodule pointer. To change the downstream XP edition, update the configuration script and its regression checks.

## Important boundaries

- Upstream source code remains under its original licenses and notices.
- The Tizandish project license covers only original downstream contributions.
- Original Windows game data is separately permissioned and is not automatically licensed by the source-code licenses.
- The current APK is ARM64-only and uses the Android debug signing configuration. It is suitable for direct testing/installation, not a Play Store production release without a production signing setup.

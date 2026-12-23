#!/usr/bin/env python3
"""Drop an unused packaged reference diagram only after a source-wide reference audit.

The original file remains in the upstream submodule checkout/history. This script
only prunes the temporary Android build input and records evidence for the APK gate.
"""
from pathlib import Path
import sys

ROOT = Path("vendor/android-port")
ASSET = ROOT / "app/src/main/assets/table.bmp"
SCAN_ROOTS = [
    ROOT / "SpaceCadetPinball",
    ROOT / "app/src/main/java",
    ROOT / "app/src/main/cpp",
    ROOT / "app/src/main/res",
]
CODE_SUFFIXES = {
    ".c", ".cc", ".cpp", ".h", ".hh", ".hpp", ".java", ".kt",
    ".xml", ".gradle", ".cmake", ".mk", ".txt",
}
REPORT = Path("asset-pruning-report.txt")


def main() -> None:
    if not ASSET.is_file():
        raise SystemExit(f"Expected candidate asset is missing: {ASSET}")

    size = ASSET.stat().st_size
    if size < 250_000:
        raise SystemExit(f"Unexpected candidate size ({size} bytes); refusing automatic pruning.")

    refs = []
    scanned = 0
    for root in SCAN_ROOTS:
        if not root.is_dir():
            raise SystemExit(f"Required source tree is missing: {root}")
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in CODE_SUFFIXES:
                continue
            # Exclude build outputs and hidden VCS data if present.
            if any(part in {".git", "build", ".gradle"} for part in path.parts):
                continue
            try:
                data = path.read_bytes()
            except OSError as exc:
                raise SystemExit(f"Could not inspect source file {path}: {exc}") from exc
            scanned += 1
            if b"table.bmp" in data.lower():
                refs.append(str(path))

    if refs:
        details = "\n".join(f"  - {item}" for item in refs[:20])
        raise SystemExit(
            "table.bmp is referenced by source; refusing to remove it:\n" + details
        )

    ASSET.unlink()
    if ASSET.exists():
        raise SystemExit("Failed to remove the verified-unused table.bmp asset.")

    REPORT.write_text(
        "\n".join([
            "Space Cadet Pinball XP 1.2.9 asset-pruning audit",
            "Candidate: app/src/main/assets/table.bmp",
            f"Original size: {size} bytes",
            f"Source files scanned: {scanned}",
            "Literal source references: 0",
            "Action: removed from this build only; upstream source file/history unchanged",
            "Verification: PASS",
            "",
        ]),
        encoding="utf-8",
    )
    print(f"PASS: removed unreferenced table.bmp ({size:,} bytes) after scanning {scanned} source files.")


if __name__ == "__main__":
    main()

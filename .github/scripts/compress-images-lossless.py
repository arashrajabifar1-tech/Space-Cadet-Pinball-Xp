#!/usr/bin/env python3
"""Convert safe Android PNG resources to pixel-exact lossless WebP when smaller.

Nine-patch PNGs are deliberately retained: their Android stretch metadata must
remain in the PNG container. Unrecognized color/metadata chunks are also skipped.
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image
import os
import tempfile

ROOT = Path("vendor/android-port/app/src/main/res")
REPORT = Path("image-optimization-report.txt")
MIN_SAVING_BYTES = 512
MIN_SAVING_RATIO = 0.01
SAFE_INFO = {"icc_profile", "exif", "xmp", "transparency"}


def pixel_bytes(image: Image.Image) -> bytes:
    return image.convert("RGBA").tobytes()


def main() -> None:
    if not ROOT.is_dir():
        raise SystemExit(f"Android resource directory missing: {ROOT}")

    report: list[str] = ["Space Cadet Pinball XP 1.2.9 lossless image optimization"]
    converted = 0
    before_total = 0
    after_total = 0
    skipped_nine_patch = 0
    skipped_metadata = 0
    skipped_not_smaller = 0

    png_files = sorted(ROOT.rglob("*.png"))
    if not png_files:
        raise SystemExit("No Android PNG resources found; refusing a no-op build.")

    for source in png_files:
        if source.name.endswith(".9.png"):
            skipped_nine_patch += 1
            continue

        try:
            with Image.open(source) as original:
                if original.format != "PNG":
                    raise SystemExit(f"Unexpected non-PNG file with .png extension: {source}")
                original.load()
                unknown = set(original.info) - SAFE_INFO
                if unknown:
                    skipped_metadata += 1
                    report.append(f"SKIP metadata {source.relative_to(ROOT)}: {','.join(sorted(unknown))}")
                    continue

                original_pixels = pixel_bytes(original)
                metadata = {
                    key: original.info[key]
                    for key in ("icc_profile", "exif", "xmp")
                    if key in original.info
                }
                target = source.with_suffix(".webp")
                if target.exists():
                    raise SystemExit(f"Refusing duplicate Android resource name: {target}")

                fd, temp_name = tempfile.mkstemp(suffix=".webp", dir=str(source.parent))
                os.close(fd)
                temp_path = Path(temp_name)
                try:
                    with Image.open(source) as image:
                        image.load()
                        rgba = image.convert("RGBA")
                        rgba.save(
                            temp_path,
                            format="WEBP",
                            lossless=True,
                            quality=100,
                            method=6,
                            exact=True,
                            **metadata,
                        )

                    with Image.open(temp_path) as optimized:
                        optimized.load()
                        if optimized.format != "WEBP" or optimized.size != original.size:
                            raise SystemExit(f"WebP validation failed for {source}")
                        if pixel_bytes(optimized) != original_pixels:
                            raise SystemExit(f"Pixel mismatch after lossless conversion: {source}")

                    original_size = source.stat().st_size
                    optimized_size = temp_path.stat().st_size
                    saving = original_size - optimized_size
                    if saving < MIN_SAVING_BYTES or saving / max(original_size, 1) < MIN_SAVING_RATIO:
                        skipped_not_smaller += 1
                        temp_path.unlink(missing_ok=True)
                        continue

                    os.replace(temp_path, target)
                    source.unlink()
                    converted += 1
                    before_total += original_size
                    after_total += optimized_size
                    report.append(
                        f"CONVERT {source.relative_to(ROOT)}: {original_size} -> {optimized_size} bytes; "
                        f"pixel-exact; saved {saving}"
                    )
                finally:
                    temp_path.unlink(missing_ok=True)
        except OSError as exc:
            raise SystemExit(f"Image optimization failed for {source}: {exc}") from exc

    saved = before_total - after_total
    report.extend([
        f"Converted PNG files: {converted}",
        f"Converted PNG bytes: {before_total}",
        f"Lossless WebP bytes: {after_total}",
        f"Lossless WebP total savings: {saved} bytes",
        f"Nine-patch PNGs retained: {skipped_nine_patch}",
        f"PNG files skipped for unhandled metadata: {skipped_metadata}",
        f"PNG files retained because WebP was not sufficiently smaller: {skipped_not_smaller}",
        "Pixel validation: exact RGBA byte comparison passed for every converted image",
    ])
    REPORT.write_text("\n".join(report) + "\n", encoding="utf-8")

    print(f"PASS: converted {converted} PNG resources to pixel-exact lossless WebP.")
    print(f"PASS: image payload reduced by {saved:,} bytes; nine-patches retained as PNG.")
    if converted == 0 or saved < 25_000:
        raise SystemExit(
            f"Insufficient image optimization ({saved:,} bytes). No release should be published."
        )


if __name__ == "__main__":
    main()

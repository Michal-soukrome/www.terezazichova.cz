#!/usr/bin/env python3
"""Generate responsive artwork images and a manifest for the static site.

For every source image in public/images/{gallery,tvorba,ja} this writes
content-hashed WebP files to public/optimized and a manifest to
src/generated/images.json.

* Regular variants (480/768/1280/1920 px) are used in `srcset`.
* A separate 2560 px "zoom" variant is created only when the source is wider
  than 1920 px. It is used exclusively by the lightbox zoom mode and is never
  part of a `srcset` or preloaded.
* Colours are converted to sRGB (embedded ICC profiles are honoured, CMYK is
  converted through its profile when it has one).
"""

import argparse
import hashlib
import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageCms, ImageOps, features, __version__ as pillow_version

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "public" / "images"
OUTPUT = ROOT / "public" / "optimized"
MANIFEST = ROOT / "src" / "generated" / "images.json"
WIDTHS = (480, 768, 1280, 1920)
ZOOM_WIDTH = 2560
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
PIPELINE_VERSION = "srgb-v4"  # bump when colour handling changes

GRAY_MODES = {"1", "L"}
HIGH_BIT_MODES = {"I", "I;16", "I;16L", "I;16B", "I;16N"}


def warn(message: str) -> None:
    print(f"warning: {message}", file=sys.stderr)


def _profile_to_srgb(image: Image.Image, profile: bytes, name: str) -> Image.Image:
    """Convert through the embedded profile; fall back to a plain convert."""
    try:
        return ImageCms.profileToProfile(
            image,
            ImageCms.ImageCmsProfile(io.BytesIO(profile)),
            ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")),
            outputMode="RGB",
            renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
            flags=ImageCms.Flags.BLACKPOINTCOMPENSATION,
        )
    except (ImageCms.PyCMSError, OSError) as error:
        warn(f"{name}: unusable ICC profile ({error}); assuming sRGB values")
        return image.convert("RGB")


def to_srgb(image: Image.Image, name: str = "image") -> Image.Image:
    """Return an 8-bit sRGB (or RGBA) copy of `image`.

    Supported: RGB, RGBA, P, 1, L, LA, CMYK and 16/32-bit greyscale.
    Anything else raises ValueError instead of producing wrong colours.
    CMYK without an embedded profile uses Pillow's naive conversion, which is
    only approximate; embed a CMYK profile in the source for exact results.
    """
    profile = image.info.get("icc_profile")
    mode = image.mode
    alpha = None

    if mode in ("RGBA", "LA", "PA") or (mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        alpha = rgba.getchannel("A")
        image = rgba.convert("RGB")
    elif mode == "P":
        image = image.convert("RGB")
    elif mode in GRAY_MODES:
        image = image.convert("RGB")
        profile = None  # greyscale profiles describe a tone curve, not RGB primaries
    elif mode in HIGH_BIT_MODES:
        image = image.point(lambda value: value * (1 / 256)).convert("L").convert("RGB")
        profile = None
    elif mode == "CMYK":
        if profile:
            image = _profile_to_srgb(image, profile, name)
        else:
            warn(f"{name}: CMYK without ICC profile; using approximate conversion")
            image = image.convert("RGB")
        profile = None
    elif mode != "RGB":
        raise ValueError(f"{name}: unsupported image mode {mode!r}")

    if profile and image.mode == "RGB":
        image = _profile_to_srgb(image, profile, name)
    if alpha is not None:
        image.putalpha(alpha)
    return image


def _fingerprint(data: bytes, quality: int) -> str:
    return hashlib.sha256(
        data + f":{quality}:{WIDTHS}:{ZOOM_WIDTH}:{pillow_version}:{features.version('webp')}:"
        f"{ImageCms.core.littlecms_version}:{PIPELINE_VERSION}".encode()
    ).hexdigest()


def _cached_files(entry: dict) -> list:
    files = list(entry.get("variants", []))
    if entry.get("zoom"):
        files.append(entry["zoom"])
    return files


def _write_variant(image: Image.Image, target_width: int, quality: int,
                   relative: Path, stem: str, expected: set) -> dict:
    width, height = image.size
    target_height = max(1, round(height * target_width / width))
    if (target_width, target_height) != image.size:
        image = image.resize((target_width, target_height), Image.Resampling.LANCZOS)
    encoded = io.BytesIO()
    image.save(encoded, "WEBP", quality=quality, method=6)
    webp = encoded.getvalue()
    content_hash = hashlib.sha256(webp).hexdigest()[:20]
    target = OUTPUT / relative.parent / f"{stem}-{content_hash}-{target_width}.webp"
    target.parent.mkdir(parents=True, exist_ok=True)
    expected.add(target)
    if not target.exists() or target.read_bytes() != webp:
        temporary = target.with_suffix(".tmp")
        temporary.write_bytes(webp)
        temporary.replace(target)
    return {
        "src": "/" + target.relative_to(ROOT / "public").as_posix(),
        "width": target_width,
        "height": target_height,
        "hash": content_hash,
    }


def optimize(quality: int) -> None:
    if not 1 <= quality <= 100:
        raise ValueError("Quality must be between 1 and 100")
    previous = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    manifest = {}
    expected = set()
    original_total = optimized_total = 0
    sources = sorted(
        p for folder in ("gallery", "tvorba", "ja")
        for p in (SOURCE / folder).rglob("*")
        if p.is_file() and p.suffix.lower() in EXTENSIONS
    )
    if not sources:
        raise RuntimeError("No source artwork images found")
    for source in sources:
        data = source.read_bytes()
        digest = _fingerprint(data, quality)
        relative = source.relative_to(SOURCE)
        key = "/images/" + relative.as_posix()
        cached = previous.get(key)
        if cached and cached.get("fingerprint") == digest:
            files = _cached_files(cached)
            paths = [ROOT / "public" / item["src"].lstrip("/") for item in files]
            if cached["variants"] and all(
                path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()[:20]
                == item["hash"] for path, item in zip(paths, files)
            ):
                expected.update(paths)
                total = sum(path.stat().st_size for path in paths)
                original_total += len(data)
                optimized_total += total
                manifest[key] = cached
                print(f"{relative}: original {len(data):,} bytes; variants {total:,} bytes (reused)")
                continue
        with Image.open(io.BytesIO(data)) as original:
            image = to_srgb(ImageOps.exif_transpose(original), str(relative))
            width, height = image.size
            variants = [
                _write_variant(image, target_width, quality, relative, source.stem, expected)
                for target_width in sorted({min(w, width) for w in WIDTHS})
            ]
            zoom = None
            if width > max(WIDTHS):
                zoom = _write_variant(image, min(ZOOM_WIDTH, width), quality,
                                      relative, source.stem, expected)
            total = sum((ROOT / "public" / item["src"].lstrip("/")).stat().st_size
                        for item in variants + ([zoom] if zoom else []))
            original_total += len(data)
            optimized_total += total
            manifest[key] = {
                "width": width, "height": height, "fingerprint": digest,
                "variants": variants, "zoom": zoom,
            }
            print(f"{relative}: original {len(data):,} bytes; variants {total:,} bytes")
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for stale in list(OUTPUT.rglob("*.webp")) + list(OUTPUT.rglob("*.tmp")):
        if stale not in expected:
            stale.unlink()
    print(f"Total originals: {original_total:,} bytes; all variants: {optimized_total:,} bytes; "
          f"difference: {original_total - optimized_total:,} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--quality", type=int, default=85)
    optimize(parser.parse_args().quality)

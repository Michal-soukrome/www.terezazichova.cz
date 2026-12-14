# Static image optimization

Source artwork lives in `public/images/gallery`, `public/images/tvorba` and
`public/images/ja`. It is never published: the build copies only generated
WebP files (`public/optimized`) into the export, and `scripts/prepare-export.mjs`
removes the source folders from `out/`. The sharing image
`public/images/og-image.jpg` is the one original that is published.

```bash
python -m pip install -r requirements-images.txt   # Pillow, pinned
python scripts/optimize_images.py                   # default quality 85
python scripts/optimize_images.py --quality 82      # optional override
```

## What the optimizer produces

| Output | Widths | Used for |
| --- | --- | --- |
| Responsive variants | 480, 768, 1280, 1920 px (never wider than the source) | `srcset` of every thumbnail and lightbox image |
| Zoom variant | up to 2560 px, only if the source is wider than 1920 px (no zoom file otherwise) | Lightbox zoom mode only |

The zoom file is **not** in any `srcset`, is never preloaded and is requested
only after the visitor presses the zoom button (`<OptimizedImage zoom />`).
Sources between 1921 and 2559 px wide get a zoom variant at their own width.

* EXIF orientation is applied; aspect ratio is preserved.
* Colour: embedded ICC profiles are converted to sRGB (relative colorimetric,
  black-point compensation). CMYK is converted through its embedded profile; a
  CMYK file **without** a profile falls back to Pillow's approximate
  conversion and prints a warning, so embed a profile (or export as sRGB) for
  exact colour. A profile that cannot be read produces a warning and the pixel
  values are assumed to be sRGB. Palette, greyscale, 1-bit, transparent and
  16/32-bit greyscale sources are converted to 8-bit sRGB. Any other mode
  (for example floating point) stops the build with a clear error instead of
  producing wrong colours.
* File names contain a content hash, so they can be cached forever.
* A fingerprint (source bytes, quality, widths, Pillow, libwebp and LittleCMS
  versions, pipeline version) decides whether to regenerate. Unchanged images
  are reused after verifying the files on disk; stale files are deleted.
* `src/generated/images.json` records source size and every variant. It, and
  `public/optimized`, are generated and git-ignored.
* Output is deterministic: a from-scratch run reproduced an identical manifest.

## Quality choice

Measured on representative artwork (`scripts` comparison, PSNR against the
Lanczos-resized source; higher is better). Size is the encoded file.

| Image (width) | q80 | q82 | q85 |
| --- | --- | --- | --- |
| Gallery 01, 1920 px | 317 KB / 35.4 dB | 351 KB / 35.9 dB | 401 KB / 36.6 dB |
| Gallery 05, 1920 px | 191 KB / 35.7 dB | 209 KB / 36.0 dB | 245 KB / 36.7 dB |
| Gallery 10, 1920 px | 180 KB / 38.1 dB | 207 KB / 38.4 dB | 257 KB / 38.9 dB |
| Painting `malba1`, 1920 px | 552 KB / 31.9 dB | 603 KB / 32.2 dB | 694 KB / 32.7 dB |
| Drawing `kresba2`, 1920 px | 390 KB / 37.9 dB | 422 KB / 38.4 dB | 483 KB / 39.4 dB |
| Print `grafika2`, 1920 px | 492 KB / 34.3 dB | 542 KB / 34.7 dB | 631 KB / 35.2 dB |

Quality 85 costs about 20-25 % more bytes than 80 for about 0.7-1.0 dB.
Side-by-side 400x300 crops of the saturated painting `malba1` at 1280 px were
indistinguishable at 100 % zoom for 80, 82 and 85. The saturated, fine-detail
paintings and prints have the lowest PSNR, so 85 is kept as the default to
favour artwork fidelity. If bandwidth matters more, 82 is the reasonable
alternative. Re-inspect on a calibrated display before lowering it.

## Using images in code

Use `src/components/OptimizedImage.tsx` with the original path (for example
`/images/gallery/01-ghmp-2025.jpg`). It looks the file up in the manifest,
emits `srcset`, `sizes`, the real `width`/`height` (no layout shift), `loading`
and `fetchpriority`, and throws at build time if the image was not generated.
Set `sizes` to the real layout width; use `priority` only for the first
visible image. In a lightbox, pass `zoom={zoomModeActive}`.

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageCms

import optimize_images


class ImageOptimizationTest(unittest.TestCase):
    def test_orientation_no_upscale_and_repeat(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "public" / "images"
            gallery = source / "gallery"
            gallery.mkdir(parents=True)
            exif = Image.Exif()
            exif[274] = 6
            Image.new("RGB", (200, 300), "red").save(gallery / "art.jpg", exif=exif)
            original = (gallery / "art.jpg").read_bytes()
            output = root / "public" / "optimized"
            manifest = root / "src" / "generated" / "images.json"
            with patch.multiple(optimize_images, ROOT=root, SOURCE=source, OUTPUT=output, MANIFEST=manifest):
                with contextlib.redirect_stdout(io.StringIO()):
                    optimize_images.optimize(85)
                    result = json.loads(manifest.read_text(encoding="utf-8"))
                    item = result["/images/gallery/art.jpg"]
                    self.assertEqual((item["width"], item["height"]), (300, 200))
                    self.assertEqual([v["width"] for v in item["variants"]], [300])
                    variant = root / "public" / item["variants"][0]["src"].lstrip("/")
                    first = variant.read_bytes()
                    modified = variant.stat().st_mtime_ns
                    optimize_images.optimize(85)
                    self.assertEqual(first, variant.read_bytes())
                    self.assertEqual(modified, variant.stat().st_mtime_ns)
                    self.assertEqual(original, (gallery / "art.jpg").read_bytes())
                    with Image.open(variant) as image:
                        self.assertEqual(image.size, (300, 200))
                    variant.write_bytes(b"corrupt")
                    optimize_images.optimize(85)
                    self.assertEqual(first, variant.read_bytes())

    def test_responsive_widths(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "public" / "images"
            (source / "gallery").mkdir(parents=True)
            Image.new("RGB", (800, 400), "blue").save(source / "gallery" / "art.jpg")
            with patch.multiple(optimize_images, ROOT=root, SOURCE=source,
                                OUTPUT=root / "public" / "optimized",
                                MANIFEST=root / "src" / "generated" / "images.json"):
                with contextlib.redirect_stdout(io.StringIO()):
                    optimize_images.optimize(85)
                data = json.loads(optimize_images.MANIFEST.read_text(encoding="utf-8"))
                variants = data["/images/gallery/art.jpg"]["variants"]
                self.assertEqual([(v["width"], v["height"]) for v in variants],
                                 [(480, 240), (768, 384), (800, 400)])

    def test_embedded_srgb_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "public" / "images"
            (source / "gallery").mkdir(parents=True)
            profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
            Image.new("RGB", (20, 20), (120, 60, 30)).save(
                source / "gallery" / "art.jpg", quality=100, icc_profile=profile
            )
            with patch.multiple(optimize_images, ROOT=root, SOURCE=source,
                                OUTPUT=root / "public" / "optimized",
                                MANIFEST=root / "src" / "generated" / "images.json"):
                with contextlib.redirect_stdout(io.StringIO()):
                    optimize_images.optimize(95)
                data = json.loads(optimize_images.MANIFEST.read_text(encoding="utf-8"))
                path = root / "public" / data["/images/gallery/art.jpg"]["variants"][0]["src"].lstrip("/")
                with Image.open(path) as image:
                    self.assertTrue(all(abs(a - b) <= 5 for a, b in zip(
                        image.getpixel((10, 10)), (120, 60, 30)
                    )))

    def _run(self, root, source, quality=85):
        with patch.multiple(optimize_images, ROOT=root, SOURCE=source,
                            OUTPUT=root / "public" / "optimized",
                            MANIFEST=root / "src" / "generated" / "images.json"):
            with contextlib.redirect_stdout(io.StringIO()):
                optimize_images.optimize(quality)
            return json.loads(optimize_images.MANIFEST.read_text(encoding="utf-8"))

    def test_zoom_variant_only_for_wide_sources(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "public" / "images" / "gallery"
            source.mkdir(parents=True)
            Image.new("RGB", (3000, 100), "green").save(source / "wide.jpg")
            Image.new("RGB", (1920, 100), "green").save(source / "exact.jpg")
            Image.new("RGB", (2000, 100), "green").save(source / "slightly.jpg")
            data = self._run(root, root / "public" / "images")
            wide = data["/images/gallery/wide.jpg"]
            self.assertEqual(wide["zoom"]["width"], 2560)
            self.assertEqual([v["width"] for v in wide["variants"]], [480, 768, 1280, 1920])
            self.assertIsNone(data["/images/gallery/exact.jpg"]["zoom"])
            self.assertEqual(data["/images/gallery/slightly.jpg"]["zoom"]["width"], 2000)
            self.assertTrue((root / "public" / wide["zoom"]["src"].lstrip("/")).is_file())

    def test_zoom_file_regenerated_when_missing(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "public" / "images" / "gallery"
            source.mkdir(parents=True)
            Image.new("RGB", (3000, 100), "green").save(source / "wide.jpg")
            data = self._run(root, root / "public" / "images")
            zoom = root / "public" / data["/images/gallery/wide.jpg"]["zoom"]["src"].lstrip("/")
            zoom.unlink()
            self._run(root, root / "public" / "images")
            self.assertTrue(zoom.is_file())

    def test_color_modes(self):
        cmyk = optimize_images.to_srgb(Image.new("CMYK", (4, 4), (0, 255, 255, 0)))
        self.assertEqual(cmyk.mode, "RGB")
        red = cmyk.getpixel((1, 1))
        self.assertTrue(red[0] > 200 and red[1] < 60 and red[2] < 60, red)
        self.assertEqual(optimize_images.to_srgb(Image.new("L", (2, 2), 128)).mode, "RGB")
        self.assertEqual(optimize_images.to_srgb(Image.new("P", (2, 2))).mode, "RGB")
        self.assertEqual(optimize_images.to_srgb(Image.new("LA", (2, 2))).mode, "RGBA")
        sixteen = optimize_images.to_srgb(Image.new("I;16", (2, 2), 65535))
        self.assertEqual(sixteen.getpixel((0, 0)), (255, 255, 255))
        with self.assertRaises(ValueError):
            optimize_images.to_srgb(Image.new("F", (2, 2)))

    def test_cmyk_jpeg_and_bad_profile_fall_back(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "public" / "images" / "gallery"
            source.mkdir(parents=True)
            Image.new("CMYK", (50, 50), (0, 255, 255, 0)).save(source / "cmyk.jpg", quality=95)
            Image.new("RGB", (50, 50), (10, 200, 30)).save(
                source / "bad.jpg", quality=95, icc_profile=b"not a profile")
            with contextlib.redirect_stderr(io.StringIO()) as errors:
                data = self._run(root, root / "public" / "images")
            self.assertIn("without ICC profile", errors.getvalue())
            self.assertIn("unusable ICC profile", errors.getvalue())
            path = root / "public" / data["/images/gallery/cmyk.jpg"]["variants"][0]["src"].lstrip("/")
            with Image.open(path) as image:
                self.assertEqual(image.mode, "RGB")
                self.assertTrue(image.getpixel((5, 5))[0] > 200)

    def test_invalid_quality(self):
        with self.assertRaises(ValueError):
            optimize_images.optimize(0)


if __name__ == "__main__":
    unittest.main()

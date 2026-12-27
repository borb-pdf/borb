"""Verify PDF JPEG color transforms, decode arrays and transparency."""

import io
import typing
import zlib

from borb.pdf.primitives import name, stream
from borb.pdf.visitor.read.image_decoder.decode_image_stream import decode_image_stream
from borb.pdf.visitor.read.image_decoder.jpeg_image_decoder import JPEGImageDecoder
from tests.test_case import TestCase


class TestJPEGImageDecoder(TestCase):
    """Check JPEG samples as PDF colors rather than standalone image colors."""

    @staticmethod
    def _get_jpeg(mode: str, color: typing.Any, **metadata: typing.Any) -> stream:
        from PIL import Image

        with Image.new(mode, (8, 8), color) as image:
            with io.BytesIO() as data:
                image.save(data, format="JPEG", quality=100, subsampling=0)
                payload = data.getvalue()
        return stream(
            {
                "Subtype": name("Image"),
                "Width": 8,
                "Height": 8,
                "BitsPerComponent": 8,
                "ColorSpace": name(
                    {"L": "DeviceGray", "RGB": "DeviceRGB", "CMYK": "DeviceCMYK"}[mode]
                ),
                "Filter": name("DCTDecode"),
                "Bytes": payload,
                **metadata,
            }
        )

    @staticmethod
    def _get_soft_mask(opacity: int, **metadata: typing.Any) -> stream:
        return stream(
            {
                "Subtype": name("Image"),
                "Width": 4,
                "Height": 4,
                "BitsPerComponent": 8,
                "ColorSpace": name("DeviceGray"),
                "Filter": name("FlateDecode"),
                "Bytes": zlib.compress(bytes([opacity] * 16)),
                **metadata,
            }
        )

    def test_jpeg_cmyk_default_decode(self) -> None:
        # Pillow's encoder writes inverted Adobe CMYK values. The JPEG
        # component samples here are zero ink, i.e. white in PDF DeviceCMYK.
        source = self._get_jpeg("CMYK", (255, 255, 255, 255))
        with decode_image_stream(source) as image:
            self.assertEqual(image.getpixel((0, 0)), (255, 255, 255, 255))

    def test_jpeg_cmyk_reversed_decode(self) -> None:
        # Reversed PDF Decode restores the standalone Adobe CMYK convention.
        # ColorTransform 1 must not override the Adobe marker's transform 0.
        source = self._get_jpeg(
            "CMYK",
            (0, 255, 255, 0),
            Decode=[1, 0] * 4,
            DecodeParms={"ColorTransform": 1},
        )
        image = JPEGImageDecoder.decode(source)
        self.assertIsNotNone(image)
        assert image is not None
        with image:
            self.assertEqual(image.getpixel((0, 0)), (255, 0, 0, 255))

    def test_jpeg_rgb_default_decode(self) -> None:
        from PIL import Image

        source = self._get_jpeg("RGB", (20, 140, 180))
        with Image.open(io.BytesIO(source["Bytes"])) as original:
            expected = original.convert("RGBA").tobytes()
        with decode_image_stream(source) as image:
            self.assertEqual(image.tobytes(), expected)

    def test_jpeg_color_transform_zero(self) -> None:
        from PIL import Image

        # A normal JFIF JPEG stores YCbCr samples. PDF ColorTransform 0
        # explicitly makes those component samples PDF RGB values instead.
        source = self._get_jpeg("RGB", (30, 180, 90), DecodeParms={"ColorTransform": 0})
        encoded = bytes(source["Bytes"])
        with Image.open(io.BytesIO(encoded)) as original:
            original.draft("YCbCr", original.size)
            self.assertEqual(original.mode, "YCbCr")
            expected = original.getpixel((0, 0))
            assert isinstance(expected, tuple)
        with decode_image_stream(source) as image:
            actual = image.getpixel((0, 0))
            self.assertEqual(actual, (*expected, 255))
        self.assertEqual(source["Bytes"], encoded)

    def test_jpeg_gray_reversed_decode(self) -> None:
        source = self._get_jpeg("L", 60, Decode=[1, 0])
        with decode_image_stream(source) as image:
            self.assertEqual(image.getpixel((0, 0)), (195, 195, 195, 255))

    def test_jpeg_color_key_uses_original_samples(self) -> None:
        source = self._get_jpeg("L", 60, Decode=[1, 0], Mask=[60, 60])
        with decode_image_stream(source) as image:
            self.assertEqual(image.getpixel((0, 0)), (195, 195, 195, 0))

    def test_jpeg_soft_mask_on_different_grid(self) -> None:
        source = self._get_jpeg("RGB", (255, 0, 0), SMask=self._get_soft_mask(80))
        with decode_image_stream(source) as image:
            self.assertEqual(image.size, (8, 8))
            pixel = image.getpixel((0, 0))
            assert isinstance(pixel, tuple)
            self.assertEqual(pixel[3], 80)

    def test_jpeg_soft_mask_matte(self) -> None:
        source = self._get_jpeg(
            "RGB", (128, 0, 0), SMask=self._get_soft_mask(128, Matte=[0, 0, 0])
        )
        with decode_image_stream(source) as image:
            pixel = image.getpixel((0, 0))
            assert isinstance(pixel, tuple)
            r, g, b, a = pixel
            self.assertGreaterEqual(r, 253)
            self.assertLessEqual(g, 2)
            self.assertLessEqual(b, 2)
            self.assertEqual(a, 128)

    def test_jpeg_separation_black(self) -> None:
        # The JPEG's grayscale samples are tints of black, not luminance.
        # Tint zero paints white, and tint one paints black.
        function = stream(
            {
                "Bytes": zlib.compress(b"{ 1 exch sub }"),
                "Filter": name("FlateDecode"),
                "FunctionType": 4,
                "Domain": [0, 1],
                "Range": [0, 1],
            }
        )
        source = self._get_jpeg(
            "L",
            255,
            ColorSpace=[
                name("Separation"),
                name("Black"),
                name("DeviceGray"),
                function,
            ],
        )
        with decode_image_stream(source) as image:
            self.assertEqual(image.getpixel((0, 0)), (0, 0, 0, 255))

    def test_jpeg_exponential_tint_function(self) -> None:
        function = {
            "FunctionType": 2,
            "Domain": [0, 1],
            "C0": [0, 0, 0, 0],
            "C1": [0, 0, 0, 1],
            "N": 2,
        }
        source = self._get_jpeg(
            "L",
            128,
            ColorSpace=[
                name("Separation"),
                name("Black"),
                name("DeviceCMYK"),
                function,
            ],
        )
        with decode_image_stream(source) as image:
            # At a tint of 128/255, N=2 maps black ink to roughly 25% coverage.
            self.assertEqual(image.getpixel((0, 0)), (191, 191, 191, 255))

    def test_jpeg_icc_color_space(self) -> None:
        from PIL import ImageCms

        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        source = self._get_jpeg(
            "RGB",
            (20, 140, 180),
            ColorSpace=[
                name("ICCBased"),
                stream(
                    {
                        "Filter": name("FlateDecode"),
                        "Bytes": zlib.compress(profile),
                        "N": 3,
                        "Alternate": name("DeviceRGB"),
                    }
                ),
            ],
        )
        image = JPEGImageDecoder.decode(source)
        self.assertIsNotNone(image)
        assert image is not None
        with image:
            self.assertEqual(image.mode, "RGBA")
            pixel = image.getpixel((0, 0))
            assert isinstance(pixel, tuple)
            self.assertLessEqual(abs(pixel[0] - 20), 2)
            self.assertLessEqual(abs(pixel[1] - 140), 2)
            self.assertLessEqual(abs(pixel[2] - 180), 2)

    def test_jpeg_explicit_stencil_mask(self) -> None:
        mask = stream(
            {
                "Subtype": name("Image"),
                "Width": 8,
                "Height": 8,
                "BitsPerComponent": 1,
                "ImageMask": True,
                "Filter": name("FlateDecode"),
                "Bytes": zlib.compress(b"\x80" * 8),
            }
        )
        source = self._get_jpeg("RGB", (30, 180, 90), Mask=mask)
        with decode_image_stream(source) as image:
            transparent = image.getpixel((0, 0))
            opaque = image.getpixel((1, 0))
            assert isinstance(transparent, tuple)
            assert isinstance(opaque, tuple)
            self.assertEqual(transparent[3], 0)
            self.assertEqual(opaque[3], 255)

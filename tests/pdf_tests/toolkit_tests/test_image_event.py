"""Verify image decoding for combinations of filters, palettes and masks."""

import base64
import io
import typing
import zlib

from borb.pdf.page import Page
from borb.pdf.primitives import hexstr, name, stream
from borb.pdf.toolkit.source.event.image_event import ImageEvent
from tests.test_case import TestCase


class TestImageEvent(TestCase):
    """Check pixels and transparency, not merely successful image decoding."""

    @staticmethod
    def _get_event(source: stream) -> ImageEvent:
        page = Page()
        page["Resources"] = {"XObject": {"Im0": source}}
        return ImageEvent(
            height=source["Height"],
            image=source["Bytes"],
            page=page,
            width=source["Width"],
            x=0,
            xobject_resource=name("Im0"),
            y=0,
        )

    @staticmethod
    def _get_flate_stream(data: bytes, **dictionary: typing.Any) -> stream:
        return stream({"Bytes": zlib.compress(data), **dictionary})

    @staticmethod
    def _get_icc_profile() -> stream:
        from PIL import ImageCms

        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        return TestImageEvent._get_flate_stream(
            profile, N=3, Alternate=name("DeviceRGB")
        )

    @staticmethod
    def _get_cal_rgb() -> list:
        return [
            name("CalRGB"),
            {
                "WhitePoint": [0.9505, 1, 1.089],
                "Gamma": [2.22221] * 3,
                "Matrix": [
                    0.4124,
                    0.2126,
                    0.0193,
                    0.3576,
                    0.71519,
                    0.1192,
                    0.1805,
                    0.0722,
                    0.9505,
                ],
            },
        ]

    @staticmethod
    def _get_stencil() -> stream:
        from PIL import Image
        from PIL.TiffImagePlugin import TiffImageFile

        # A two-row, byte-aligned test pattern. The TIFF writer supplies
        # real CCITT Group 4 bytes; only the compressed strip enters PDF.
        with Image.new("1", (8, 2), 1) as image:
            image.putpixel((0, 0), 0)
            image.putpixel((7, 1), 0)
            with io.BytesIO() as data:
                image.save(data, format="TIFF", compression="group4")
                data.seek(0)
                with Image.open(data) as tiff:
                    assert isinstance(tiff, TiffImageFile)
                    offset = tiff.tag_v2[273][0]
                    count = tiff.tag_v2[279][0]
                    photometric = tiff.tag_v2[262]
                data.seek(offset)
                payload = data.read(count)
        return stream(
            {
                "Bytes": payload,
                "Filter": name("CCITTFaxDecode"),
                "Width": 8,
                "Height": 2,
                "BitsPerComponent": 1,
                "ImageMask": True,
                "Subtype": name("Image"),
                "DecodeParms": {
                    "Columns": 8,
                    "Rows": 2,
                    "K": -1,
                    "BlackIs1": photometric == 1,
                },
            }
        )

    def test_indexed_icc_palette_with_eol_and_soft_mask(self) -> None:
        palette = self._get_flate_stream(bytes([255, 0, 0, 0, 255, 0]) + b"\r")
        mask = self._get_flate_stream(
            b"\x80",
            Width=2,
            Height=1,
            BitsPerComponent=1,
            Subtype=name("Image"),
            ColorSpace=name("DeviceGray"),
        )
        source = self._get_flate_stream(
            b"\x40",
            Width=2,
            Height=1,
            BitsPerComponent=1,
            Subtype=name("Image"),
            ColorSpace=[
                name("Indexed"),
                [name("ICCBased"), self._get_icc_profile()],
                1,
                palette,
            ],
            SMask=mask,
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(image.size, (2, 1))
            self.assertEqual(image.getpixel((0, 0)), (255, 0, 0, 255))
            self.assertEqual(image.getpixel((1, 0)), (0, 255, 0, 0))

    def test_icc_png_predictor_and_soft_mask(self) -> None:
        # Row 1: Sub; row 2: Up. The mask independently uses Sub and Up.
        pixels = bytes([1, 255, 0, 0, 1, 255, 0, 2, 1, 0, 255, 255, 1, 255])
        mask = self._get_flate_stream(
            bytes([1, 255, 129, 2, 1, 127]),
            Width=2,
            Height=2,
            BitsPerComponent=8,
            Subtype=name("Image"),
            ColorSpace=name("DeviceGray"),
            DecodeParms={"Predictor": 15, "Columns": 2, "Colors": 1},
        )
        source = self._get_flate_stream(
            pixels,
            Width=2,
            Height=2,
            BitsPerComponent=8,
            Subtype=name("Image"),
            ColorSpace=[name("ICCBased"), self._get_icc_profile()],
            DecodeParms={"Predictor": 15, "Columns": 2, "Colors": 3},
            SMask=mask,
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(image.getpixel((0, 0)), (255, 0, 0, 255))
            self.assertEqual(image.getpixel((1, 0)), (0, 255, 0, 128))
            self.assertEqual(image.getpixel((0, 1)), (0, 0, 255, 0))
            self.assertEqual(image.getpixel((1, 1)), (255, 0, 255, 255))

    def test_indexed_four_bit_rows(self) -> None:
        # Three pixels per row. The unused low nibble must not bleed into
        # the next row.
        palette = bytes([0, 0, 0, 255, 0, 0, 0, 255, 0, 0, 0, 255]) + bytes(36)
        source = self._get_flate_stream(
            bytes([0x12, 0x3F, 0x32, 0x1F]),
            Width=3,
            Height=2,
            BitsPerComponent=4,
            Subtype=name("Image"),
            ColorSpace=[name("Indexed"), name("DeviceRGB"), 15, hexstr(palette.hex())],
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(
                [
                    image.getpixel((x, y))
                    for y in range(image.height)
                    for x in range(image.width)
                ],
                [
                    (255, 0, 0, 255),
                    (0, 255, 0, 255),
                    (0, 0, 255, 255),
                    (0, 0, 255, 255),
                    (0, 255, 0, 255),
                    (255, 0, 0, 255),
                ],
            )

    def test_device_gray_one_bit_decode(self) -> None:
        source = self._get_flate_stream(
            b"\xa0",
            Width=3,
            Height=1,
            BitsPerComponent=1,
            Subtype=name("Image"),
            ColorSpace=name("DeviceGray"),
            Decode=[1, 0],
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(
                [
                    image.getpixel((x, y))
                    for y in range(image.height)
                    for x in range(image.width)
                ],
                [(0, 0, 0, 255), (255, 255, 255, 255), (0, 0, 0, 255)],
            )

    def test_tiff_predictor_cmyk(self) -> None:
        from PIL import Image

        data = bytes([0, 255, 255, 0, 255, 0, 0, 0])
        predicted = bytes([0, 255, 255, 0, 255, 1, 1, 0])
        source = self._get_flate_stream(
            predicted,
            Width=2,
            Height=1,
            BitsPerComponent=8,
            Subtype=name("Image"),
            ColorSpace=name("DeviceCMYK"),
            DecodeParms={
                "Predictor": 2,
                "Columns": 2,
                "Colors": 4,
                "BitsPerComponent": 8,
            },
        )
        with Image.frombytes("CMYK", (2, 1), data) as expected:
            with self._get_event(source).get_image_as_pil_image() as actual:
                self.assertEqual(actual.tobytes(), expected.convert("RGBA").tobytes())

    def test_cal_rgb_ascii85_indexed(self) -> None:
        palette = stream(
            {
                "Filter": [name("ASCII85Decode"), name("FlateDecode")],
                "Bytes": base64.a85encode(
                    zlib.compress(bytes([255, 0, 0, 0, 255, 0])), adobe=True
                ),
            }
        )
        source = stream(
            {
                "Filter": [name("ASCII85Decode"), name("FlateDecode")],
                "Bytes": base64.a85encode(zlib.compress(bytes([0, 1])), adobe=True),
                "Width": 2,
                "Height": 1,
                "BitsPerComponent": 8,
                "Subtype": name("Image"),
                "ColorSpace": [name("Indexed"), self._get_cal_rgb(), 1, palette],
            }
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            for index, expected in enumerate(((255, 0, 0, 255), (0, 255, 0, 255))):
                pixel = image.getpixel((index, 0))
                assert isinstance(pixel, tuple)
                for actual, value in zip(pixel, expected):
                    self.assertLessEqual(abs(actual - value), 2)

    def test_cal_rgb_ascii85_jpeg(self) -> None:
        from PIL import Image

        with Image.new("RGB", (4, 4), (255, 0, 0)) as image, io.BytesIO() as data:
            image.save(data, format="JPEG")
            payload = base64.a85encode(data.getvalue(), adobe=True)
        source = stream(
            {
                "Filter": [name("ASCII85Decode"), name("DCTDecode")],
                "Bytes": payload,
                "Width": 4,
                "Height": 4,
                "BitsPerComponent": 8,
                "Subtype": name("Image"),
                "ColorSpace": self._get_cal_rgb(),
            }
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            pixel = image.getpixel((0, 0))
            assert isinstance(pixel, tuple)
            r, g, b, a = pixel
            self.assertGreaterEqual(r, 250)
            self.assertLessEqual(g, 5)
            self.assertLessEqual(b, 5)
            self.assertEqual(a, 255)

    def test_ccitt_group4_stencil(self) -> None:
        with self._get_event(self._get_stencil()).get_image_as_pil_image() as image:
            self.assertEqual(image.getpixel((0, 0)), (0, 0, 0, 255))
            self.assertEqual(image.getpixel((7, 1)), (0, 0, 0, 255))
            self.assertEqual(image.getpixel((1, 0)), (0, 0, 0, 0))

    def test_ccitt_explicit_mask(self) -> None:
        source = self._get_flate_stream(
            bytes([255, 0, 0] * 16),
            Width=8,
            Height=2,
            BitsPerComponent=8,
            Subtype=name("Image"),
            ColorSpace=name("DeviceRGB"),
            Mask=self._get_stencil(),
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(image.getpixel((0, 0)), (255, 0, 0, 255))
            self.assertEqual(image.getpixel((1, 0)), (255, 0, 0, 0))

    def test_invalid_palette_surplus_is_not_silently_discarded(self) -> None:
        from PIL import UnidentifiedImageError

        palette = self._get_flate_stream(bytes([255, 0, 0, 0, 255, 0]) + b"X")
        source = self._get_flate_stream(
            bytes([0, 1]),
            Width=2,
            Height=1,
            BitsPerComponent=8,
            Subtype=name("Image"),
            ColorSpace=[
                name("Indexed"),
                [name("ICCBased"), self._get_icc_profile()],
                1,
                palette,
            ],
        )
        with self.assertRaises(UnidentifiedImageError):
            self._get_event(source).get_image_as_pil_image()

    def test_flate_stencil_with_padded_rows(self) -> None:
        source = self._get_flate_stream(
            bytes([0x7F, 0x80, 0xFF, 0x00]) + b"\n",
            Filter=name("FlateDecode"),
            Width=9,
            Height=2,
            BitsPerComponent=1,
            ImageMask=True,
            Subtype=name("Image"),
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(
                [
                    typing.cast(
                        typing.Tuple[int, int, int, int], image.getpixel((x, y))
                    )[3]
                    for y in range(image.height)
                    for x in range(image.width)
                ],
                [255] + [0] * 16 + [255],
            )
        source["Decode"] = [1, 0]
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(
                [
                    typing.cast(
                        typing.Tuple[int, int, int, int], image.getpixel((x, y))
                    )[3]
                    for y in range(image.height)
                    for x in range(image.width)
                ],
                [0] + [255] * 16 + [0],
            )

    def test_flate_explicit_mask(self) -> None:
        mask = self._get_flate_stream(
            b"\x40",
            Filter=name("FlateDecode"),
            Width=2,
            Height=1,
            BitsPerComponent=1,
            ImageMask=True,
            Subtype=name("Image"),
        )
        source = self._get_flate_stream(
            bytes([0, 1]),
            Width=2,
            Height=1,
            BitsPerComponent=8,
            Subtype=name("Image"),
            ColorSpace=[name("Indexed"), name("DeviceRGB"), 1, hexstr("ff000000ff00")],
            Mask=mask,
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(image.getpixel((0, 0)), (255, 0, 0, 255))
            self.assertEqual(image.getpixel((1, 0)), (0, 255, 0, 0))

    def test_jpeg_soft_mask(self) -> None:
        from PIL import Image

        with Image.frombytes("L", (2, 1), b"\x00\xff") as gray, io.BytesIO() as data:
            gray.save(data, format="JPEG", quality=100)
            payload = data.getvalue()
        with Image.open(io.BytesIO(payload)) as jpeg:
            alpha = jpeg.tobytes()
        mask = stream(
            {
                "Bytes": payload,
                "Filter": name("DCTDecode"),
                "Width": 2,
                "Height": 1,
                "BitsPerComponent": 8,
                "ColorSpace": name("DeviceGray"),
                "Subtype": name("Image"),
            }
        )
        source = self._get_flate_stream(
            bytes([0, 1]),
            Width=2,
            Height=1,
            BitsPerComponent=8,
            Subtype=name("Image"),
            ColorSpace=[name("Indexed"), name("DeviceRGB"), 1, hexstr("ff000000ff00")],
            SMask=mask,
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(image.getpixel((0, 0)), (255, 0, 0, alpha[0]))
            self.assertEqual(image.getpixel((1, 0)), (0, 255, 0, alpha[1]))

    def test_sampled_tint_function(self) -> None:
        function = self._get_flate_stream(
            b"\xff\x00",
            Filter=name("FlateDecode"),
            FunctionType=0,
            Domain=[0, 1],
            Range=[0, 1],
            Size=[2],
            BitsPerSample=8,
        )
        source = self._get_flate_stream(
            bytes([0, 128, 255]),
            Width=3,
            Height=1,
            BitsPerComponent=8,
            Subtype=name("Image"),
            ColorSpace=[
                name("Separation"),
                name("Black"),
                name("DeviceGray"),
                function,
            ],
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(
                [image.getpixel((x, 0)) for x in range(image.width)],
                [(255, 255, 255, 255), (127, 127, 127, 255), (0, 0, 0, 255)],
            )

    def test_calculator_tint_function(self) -> None:
        function = self._get_flate_stream(
            b"{ dup .5 gt { pop 1 } if }",
            Filter=name("FlateDecode"),
            FunctionType=4,
            Domain=[0, 1],
            Range=[0, 1],
        )
        source = self._get_flate_stream(
            bytes([0, 64, 200]),
            Width=3,
            Height=1,
            BitsPerComponent=8,
            Subtype=name("Image"),
            ColorSpace=[
                name("Separation"),
                name("Black"),
                name("DeviceGray"),
                function,
            ],
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(
                [image.getpixel((x, 0)) for x in range(image.width)],
                [(0, 0, 0, 255), (64, 64, 64, 255), (255, 255, 255, 255)],
            )

    def test_indexed_device_n_calculator(self) -> None:
        function = self._get_flate_stream(
            b"{ 5 3 roll pop pop }",
            Filter=name("FlateDecode"),
            FunctionType=4,
            Domain=[0, 1] * 5,
            Range=[0, 1] * 3,
        )
        source = self._get_flate_stream(
            bytes([0, 1]),
            Width=2,
            Height=1,
            BitsPerComponent=8,
            Subtype=name("Image"),
            ColorSpace=[
                name("Indexed"),
                [
                    name("DeviceN"),
                    [name(x) for x in ("A", "B", "C", "D", "E")],
                    name("DeviceRGB"),
                    function,
                ],
                1,
                hexstr("0000ff0000000000ff00"),
            ],
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(
                [image.getpixel((x, 0)) for x in range(image.width)],
                [(255, 0, 0, 255), (0, 255, 0, 255)],
            )

    def test_unsupported_calculator_is_rejected(self) -> None:
        from PIL import UnidentifiedImageError

        for program in (b"{ run }", b"{ 999 index }", b"{ 0 div }", b"{ { } { }"):
            with self.subTest(program=program):
                function = self._get_flate_stream(
                    program,
                    Filter=name("FlateDecode"),
                    FunctionType=4,
                    Domain=[0, 1],
                    Range=[0, 1],
                )
                source = self._get_flate_stream(
                    b"\x80",
                    Width=1,
                    Height=1,
                    BitsPerComponent=8,
                    Subtype=name("Image"),
                    ColorSpace=[
                        name("Separation"),
                        name("Black"),
                        name("DeviceGray"),
                        function,
                    ],
                )
                with self.assertRaises(UnidentifiedImageError):
                    self._get_event(source).get_image_as_pil_image()

    def test_ccitt_group4_byte_aligned_rows(self) -> None:
        # Row 1: white. Row 2: horizontal mode with zero white and eight
        # black pixels. Row 3: two vertical transitions, repeating row 2.
        rows = ["1", "00100110101000101", "11"]
        data = "".join(row + "0" * (-len(row) % 8) for row in rows)
        data += "000000000001000000000001"
        payload = int(data, 2).to_bytes(len(data) // 8, "big")
        source = stream(
            {
                "Bytes": payload,
                "Filter": name("CCITTFaxDecode"),
                "Width": 8,
                "Height": 3,
                "BitsPerComponent": 1,
                "ColorSpace": name("DeviceGray"),
                "Subtype": name("Image"),
                "DecodeParms": {
                    "Columns": 8,
                    "Rows": 3,
                    "K": -1,
                    "EncodedByteAlign": True,
                },
            }
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(image.size, (8, 3))
            self.assertEqual(image.getpixel((0, 0)), (255, 255, 255, 255))
            self.assertEqual(image.getpixel((7, 1)), (0, 0, 0, 255))
            self.assertEqual(image.getpixel((0, 2)), (0, 0, 0, 255))

    def test_indexed_image_with_different_sized_jpeg_mask(self) -> None:
        from PIL import Image

        with Image.frombytes("L", (4, 2), bytes([0, 0, 255, 255] * 2)) as opacity:
            with io.BytesIO() as data:
                opacity.save(data, format="JPEG", quality=100)
                mask = stream(
                    {
                        "Bytes": data.getvalue(),
                        "Filter": name("DCTDecode"),
                        "Width": 4,
                        "Height": 2,
                        "BitsPerComponent": 8,
                        "ColorSpace": name("DeviceGray"),
                        "Subtype": name("Image"),
                    }
                )
        source = self._get_flate_stream(
            b"\x00\x01",
            Width=2,
            Height=1,
            BitsPerComponent=8,
            Subtype=name("Image"),
            ColorSpace=[
                name("Indexed"),
                name("DeviceRGB"),
                1,
                hexstr("ff000000ff00"),
            ],
            SMask=mask,
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(image.size, (2, 1))
            self.assertEqual(image.getpixel((0, 0)), (255, 0, 0, 0))
            self.assertEqual(image.getpixel((1, 0)), (0, 255, 0, 255))

    def test_jpx_off_by_one_tile_part_count(self) -> None:
        from PIL import Image, features
        from struct import pack

        if not features.check("jpg_2000"):
            self.skipTest("Pillow has no JPEG 2000 support.")

        # Make an actual JPEG 2000 image with two tile-parts. The second
        # part contains no packets, so the decoded pixels are unchanged.
        with Image.new("RGB", (8, 8), (255, 0, 0)) as original:
            with io.BytesIO() as data:
                original.save(data, format="JPEG2000", no_jp2=True, num_resolutions=2)
                payload = bytearray(data.getvalue())
        first = payload.index(b"\xff\x90")
        self.assertEqual(payload[first + 11], 1)
        payload[-2:] = (
            b"\xff\x90" + pack(">HHIBB", 10, 0, 14, 1, 1) + b"\xff\x93\xff\xd9"
        )
        # Both tile-parts incorrectly declare one part rather than two.
        source = stream(
            {
                "Bytes": bytes(payload),
                "Filter": name("JPXDecode"),
                "Width": 8,
                "Height": 8,
                "BitsPerComponent": 8,
                "ColorSpace": name("DeviceRGB"),
                "Subtype": name("Image"),
            }
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(image.size, (8, 8))
            self.assertEqual(image.tobytes(), bytes([255, 0, 0, 255] * 64))
        self.assertEqual(source["Bytes"], bytes(payload))

    def test_oversized_soft_mask_honors_declared_samples(self) -> None:
        from PIL import UnidentifiedImageError

        mask = self._get_flate_stream(
            bytes([12, 240, 100, 200]),
            Width=2,
            Height=1,
            BitsPerComponent=8,
            Subtype=name("Image"),
            ColorSpace=name("DeviceGray"),
        )
        source = self._get_flate_stream(
            bytes([255, 0, 0, 0, 255, 0]),
            Width=2,
            Height=1,
            BitsPerComponent=8,
            Subtype=name("Image"),
            ColorSpace=name("DeviceRGB"),
            SMask=mask,
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(image.getpixel((0, 0)), (255, 0, 0, 12))
            self.assertEqual(image.getpixel((1, 0)), (0, 255, 0, 240))
        mask["Bytes"] = zlib.compress(bytes([12, 240, 100]))
        with self.assertRaises(UnidentifiedImageError):
            self._get_event(source).get_image_as_pil_image()

    def test_sixteen_bit_samples_and_soft_mask(self) -> None:
        from struct import pack

        mask = self._get_flate_stream(
            pack(">HH", 0x8000, 0xFFFF),
            Width=2,
            Height=1,
            BitsPerComponent=16,
            Subtype=name("Image"),
            ColorSpace=name("DeviceGray"),
        )
        source = self._get_flate_stream(
            pack(">6H", 0xFFFF, 0x8000, 0, 0, 0xFFFF, 0),
            Width=2,
            Height=1,
            BitsPerComponent=16,
            Subtype=name("Image"),
            ColorSpace=name("DeviceRGB"),
            SMask=mask,
        )
        with self._get_event(source).get_image_as_pil_image() as image:
            self.assertEqual(image.getpixel((0, 0)), (255, 128, 0, 128))
            self.assertEqual(image.getpixel((1, 0)), (0, 255, 0, 255))

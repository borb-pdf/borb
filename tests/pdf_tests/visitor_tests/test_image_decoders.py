"""Check the direct image decoder interface and fallback behavior."""

import io
import zlib
from unittest.mock import patch

from borb.pdf.page import Page
from borb.pdf.primitives import name, stream
from borb.pdf.toolkit.source.event.image_event import ImageEvent
from borb.pdf.visitor.read.image_decoder.decode_image_stream import decode_image_stream
from borb.pdf.visitor.read.image_decoder.flate_image_decoder import FlateImageDecoder
from borb.pdf.visitor.read.image_decoder.flate_stencil_decoder import (
    FlateStencilDecoder,
)
from borb.pdf.visitor.read.image_decoder.png_predictor_image_decoder import (
    PNGPredictorImageDecoder,
)
from tests.test_case import TestCase


class TestImageDecoders(TestCase):
    """Check that independent decoders work without an ImageEvent."""

    @staticmethod
    def _get_flate_image(rgb: bytes) -> stream:
        return stream(
            {
                "Subtype": name("Image"),
                "Width": 1,
                "Height": 1,
                "BitsPerComponent": 8,
                "ColorSpace": name("DeviceRGB"),
                "Filter": name("FlateDecode"),
                "Bytes": zlib.compress(rgb),
            }
        )

    def test_decode_image_stream(self) -> None:
        source = self._get_flate_image(b"\xff\x00\x00")

        # Each strategy can be called without a page or event.
        self.assertIsNone(FlateStencilDecoder.decode(source))
        self.assertIsNone(PNGPredictorImageDecoder.decode(source))
        image = FlateImageDecoder.decode(source)
        self.assertIsNotNone(image)
        assert image is not None
        with image:
            self.assertEqual(image.getpixel((0, 0)), (255, 0, 0, 255))

        # The dispatcher returns the same image and stops at the first match.
        with decode_image_stream(source) as decoded:
            self.assertEqual(decoded.getpixel((0, 0)), (255, 0, 0, 255))

    def test_decode_image_stream_after_rejected_variant(self) -> None:
        source = self._get_flate_image(b"\x00\xff\x00")
        with patch.object(
            FlateStencilDecoder, "decode", side_effect=ValueError("Invalid stencil")
        ):
            with decode_image_stream(source) as decoded:
                self.assertEqual(decoded.getpixel((0, 0)), (0, 255, 0, 255))

    def test_event_decodes_stored_bytes(self) -> None:
        source = self._get_flate_image(b"\xff\x00\x00")
        stored_bytes = zlib.compress(b"\x00\xff\x00")
        page = Page()
        page["Resources"] = {"XObject": {"Im0": source}}
        event = ImageEvent(
            height=1,
            image=bytearray(stored_bytes),
            page=page,
            width=1,
            x=0,
            xobject_resource=name("Im0"),
            y=0,
        )
        with event.get_image_as_pil_image() as decoded:
            self.assertEqual(decoded.getpixel((0, 0)), (0, 255, 0, 255))

        # Decoding an event must not replace the original XObject's bytes.
        with decode_image_stream(source) as decoded:
            self.assertEqual(decoded.getpixel((0, 0)), (255, 0, 0, 255))

    def test_event_decodes_standalone_image(self) -> None:
        from PIL import Image

        with Image.new("RGB", (1, 1), (12, 34, 56)) as image:
            with io.BytesIO() as data:
                image.save(data, format="PNG")
                payload = data.getvalue()
        event = ImageEvent(
            height=1,
            image=bytearray(payload),
            page=Page(),
            width=1,
            x=0,
            xobject_resource=name(""),
            y=0,
        )
        with event.get_image_as_pil_image() as decoded:
            self.assertEqual(decoded.getpixel((0, 0)), (12, 34, 56, 255))

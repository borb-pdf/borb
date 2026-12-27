#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode Predictor 15 in the color stream, soft mask, or both."""

from __future__ import annotations

import typing
from borb.pdf.primitives import stream

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]


class PNGPredictorImageDecoder:
    """Decode Predictor 15 in the color stream, soft mask, or both."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __get_pixel_dimensions(*, source: stream) -> tuple[int, int] | None:
        """Return positive pixel dimensions within Pillow's pixel limit."""
        from PIL import Image  # type: ignore[import-not-found]

        width, height = source.get("Width"), source.get("Height")
        # Pixel dimensions must be integer counts.
        if not isinstance(width, int) or not isinstance(height, int):
            return None
        # An image must have nonzero positive pixel dimensions.
        if width <= 0 or height <= 0:
            return None
        if (
            Image.MAX_IMAGE_PIXELS is not None
            and width * height > Image.MAX_IMAGE_PIXELS
        ):
            raise ValueError("Image exceeds the Pillow pixel limit.")
        return width, height

    @staticmethod
    def __get_png_samples(
        *, channels: int, height: int, idat: bytes, width: int
    ) -> bytes:
        """Wrap predictor rows in a PNG container and let Pillow decode them."""
        import zlib
        from io import BytesIO
        from struct import pack
        from PIL import Image  # type: ignore[import-not-found]

        def chunk(*, body: bytes, kind: bytes) -> bytes:
            return (
                pack(">I", len(body))
                + kind
                + body
                + pack(">I", zlib.crc32(kind + body))
            )

        # Four-channel PNG is only a byte carrier for CMYK here.
        color_type = {1: 0, 3: 2, 4: 6}[channels]
        png = (
            b"\x89PNG\r\n\x1a\n"
            + chunk(
                body=pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0),
                kind=b"IHDR",
            )
            + chunk(body=idat, kind=b"IDAT")
            + chunk(body=b"", kind=b"IEND")
        )
        with Image.open(BytesIO(png), formats=("PNG",)) as image:
            return image.tobytes()

    @staticmethod
    def __has_png_predictor(source: stream) -> bool:
        """Return whether the sample stream declares PNG Predictor 15."""
        params = source.get("DecodeParms")
        if isinstance(params, list) and len(params) == 1:
            params = params[0]
        if not isinstance(params, dict):
            return False
        return params.get("Predictor", 1) == 15

    @staticmethod
    def __inflate_limited(*, max_bytes: int, payload: bytes | bytearray) -> bytes:
        """Inflate a complete zlib stream, with a cap on decoded bytes."""
        import zlib

        decoder = zlib.decompressobj()
        data = decoder.decompress(payload, max_bytes + 1)
        # The decoded data may not exceed its expected size limit.
        if len(data) > max_bytes:
            raise ValueError("Truncated or oversized Flate stream.")

        # A truncated zlib stream has not reached its end marker.
        if not decoder.eof:
            raise ValueError("Truncated or oversized Flate stream.")
        return data

    #
    # PUBLIC
    #

    @staticmethod
    def decode(source: stream) -> typing.Optional[PILImage]:
        """Decode Predictor 15 in the color stream, soft mask, or both."""
        from borb.pdf.primitives import stream
        from PIL import Image  # type: ignore[import-not-found]

        obj = source
        if obj.get("Subtype") != "Image":
            return None

        mask = obj.get("SMask")
        # Neither color nor mask samples need this decoder without Predictor 15.
        if not PNGPredictorImageDecoder.__has_png_predictor(source):
            if not isinstance(mask, stream):
                return None
            if not PNGPredictorImageDecoder.__has_png_predictor(mask):
                return None

        size = PNGPredictorImageDecoder.__get_pixel_dimensions(source=obj)
        if size is None:
            return None
        width, height = size

        used_png = False

        def samples(*, channels: int, payload: object, xobj: stream) -> bytes | None:
            nonlocal used_png
            # Sample decoding applies only to image XObjects.
            if xobj.get("Subtype") != "Image":
                return None

            # This path handles Flate compression only.
            if xobj.get("Filter") not in ("FlateDecode", ["FlateDecode"]):
                return None

            # This variant requires eight-bit components.
            if xobj.get("BitsPerComponent") != 8:
                return None

            # Stencil samples require a coverage decoder.
            if xobj.get("ImageMask", False):
                return None

            # Explicit masks require a different decoder.
            if xobj.get("Mask") is not None:
                return None

            # Only default sample ranges are supported in this path.
            if xobj.get("Decode") not in (None, [0, 1] * channels):
                return None

            # The compressed samples must be available as bytes.
            if not isinstance(payload, (bytes, bytearray)):
                return None

            params = xobj.get("DecodeParms")
            if isinstance(params, list) and len(params) == 1:
                params = params[0]
            if params is None:
                params = {}
            if not isinstance(params, dict):
                return None

            predictor = params.get("Predictor", 1)
            # Predictor 1 leaves the samples unchanged. This specialized
            # decoder otherwise requires PNG predictor 15 with matching rows.
            if predictor != 1:
                if predictor != 15:
                    return None
                if params.get("BitsPerComponent", 8) != 8:
                    return None
                if params.get("Colors", 1) != channels:
                    return None
                if params.get("Columns", 1) != width:
                    return None

            stride = width * channels + int(predictor == 15)
            expected = stride * height
            raw = PNGPredictorImageDecoder.__inflate_limited(
                max_bytes=expected, payload=payload
            )
            if len(raw) != expected:
                raise ValueError("Invalid Flate image sample data.")
            if predictor == 1:
                return raw
            if any(raw[row] > 4 for row in range(0, expected, stride)):
                raise ValueError("Invalid PNG row filter.")
            used_png = True
            return PNGPredictorImageDecoder.__get_png_samples(
                channels=channels, height=height, idat=bytes(payload), width=width
            )

        space = obj.get("ColorSpace")
        modes = {
            "DeviceGray": ("L", 1),
            "DeviceRGB": ("RGB", 3),
            "DeviceCMYK": ("CMYK", 4),
        }
        # Device color spaces are represented by names.
        if not isinstance(space, str):
            return None

        # Pillow must have a matching mode for this device color space.
        if space not in modes:
            return None
        mode, channels = modes[space]
        color = samples(channels=channels, payload=source.get("Bytes"), xobj=obj)
        if color is None:
            return None

        alpha = None
        if mask is not None:
            # The soft mask must be a stream.
            if not isinstance(mask, stream):
                return None

            # The mask must represent grayscale opacity.
            if mask.get("ColorSpace") != "DeviceGray":
                return None

            # This path expects matching image and mask dimensions.
            if (mask.get("Width"), mask.get("Height")) != size:
                return None

            # Matte correction is not handled by this path.
            if mask.get("Matte") is not None:
                return None

            # Nested soft masks are not handled by this path.
            if mask.get("SMask") is not None:
                return None
            alpha = samples(channels=1, payload=mask.get("Bytes"), xobj=mask)
            if alpha is None:
                return None

        if not used_png:
            return None
        with Image.frombytes(mode, size, color) as image:
            rgba = image.convert("RGBA")
        if alpha is not None:
            with Image.frombytes("L", size, alpha) as mask_image:
                rgba.putalpha(mask_image)
        return rgba

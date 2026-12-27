#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode plain Flate samples with a grayscale soft mask."""

from __future__ import annotations

import typing
from borb.pdf.primitives import stream

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]


class FlateSoftMaskImageDecoder:
    """Decode plain Flate samples with a grayscale soft mask."""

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
    def __get_samples(
        *, channels: int, size: tuple[int, int], source: stream
    ) -> bytes | None:
        """Read a complete plane of unpredicted eight-bit samples."""
        payload = source.get("Bytes")
        # Sample decoding applies only to image XObjects.
        if source.get("Subtype") != "Image":
            return None

        # This path handles Flate compression only.
        if source.get("Filter") not in ("FlateDecode", ["FlateDecode"]):
            return None

        # This variant requires eight-bit components.
        if source.get("BitsPerComponent") != 8:
            return None

        # Stencil samples require a coverage decoder.
        if source.get("ImageMask", False):
            return None

        # Explicit masks require a different decoder.
        if source.get("Mask") is not None:
            return None

        # Only default sample ranges are supported in this path.
        if source.get("Decode") not in (None, [0, 1] * channels):
            return None

        # The compressed samples must be available as bytes.
        if not isinstance(payload, (bytes, bytearray)):
            return None

        params = source.get("DecodeParms")
        if isinstance(params, list) and len(params) == 1:
            params = params[0]
        if params is None:
            params = {}
        if not isinstance(params, dict):
            return None

        # This decoder handles only rows without a predictor.
        if params.get("Predictor", 1) != 1:
            return None

        expected = size[0] * size[1] * channels
        raw = FlateSoftMaskImageDecoder.__inflate_limited(
            max_bytes=expected, payload=payload
        )
        if len(raw) != expected:
            raise ValueError("Invalid Flate image sample data.")
        return raw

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
        """Decode plain Flate samples with a grayscale soft mask."""
        from PIL import Image  # type: ignore[import-not-found]

        # Only image XObjects provide PDF sample metadata.
        if source.get("Subtype") != "Image":
            return None

        mask = source.get("SMask")
        # This decoder needs a grayscale soft-mask stream.
        if not isinstance(mask, stream):
            return None

        size = FlateSoftMaskImageDecoder.__get_pixel_dimensions(source=source)
        if size is None:
            return None

        space = source.get("ColorSpace")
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
        color = FlateSoftMaskImageDecoder.__get_samples(
            channels=channels, size=size, source=source
        )
        if color is None:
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
        alpha = FlateSoftMaskImageDecoder.__get_samples(
            channels=1, size=size, source=mask
        )
        if alpha is None:
            return None

        with Image.frombytes(mode, size, color) as image:
            rgba = image.convert("RGBA")
        with Image.frombytes("L", size, alpha) as mask_image:
            rgba.putalpha(mask_image)
        return rgba

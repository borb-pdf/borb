#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode an unmasked, 8-bit ICCBased RGB image to sRGB."""

from __future__ import annotations

import typing
from borb.pdf.primitives import stream

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]


class FlateICCRGBImageDecoder:
    """Decode an unmasked, 8-bit ICCBased RGB image to sRGB."""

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

    @staticmethod
    def __read_raw_or_flate(
        *,
        exact_bytes: int | None = None,
        max_bytes: int,
        payload: object,
        source: stream,
    ) -> bytes | None:
        """Read an unfiltered or single-Flate stream without a predictor."""
        if not isinstance(payload, (bytes, bytearray)):
            return None
        params = source.get("DecodeParms")
        if isinstance(params, list) and len(params) == 1:
            params = params[0]
        # This helper reads byte streams, not predictor-transformed samples.
        if params is not None:
            if not isinstance(params, dict):
                return None
            if params.get("Predictor", 1) != 1:
                return None

        filter_name = source.get("Filter")
        if filter_name is None:
            if len(payload) > max_bytes:
                raise ValueError("Oversized raw stream.")
            data = bytes(payload)
        elif filter_name in ("FlateDecode", ["FlateDecode"]):
            data = FlateICCRGBImageDecoder.__inflate_limited(
                max_bytes=max_bytes, payload=payload
            )
        else:
            return None
        if exact_bytes is not None and len(data) != exact_bytes:
            raise ValueError("Unexpected decoded stream length.")
        return data

    #
    # PUBLIC
    #

    @staticmethod
    def decode(source: stream) -> typing.Optional[PILImage]:
        """Decode an unmasked, 8-bit ICCBased RGB image to sRGB."""
        from io import BytesIO

        from borb.pdf.primitives import stream
        from PIL import Image  # type: ignore[import-not-found]

        obj = source
        # This decoder needs an image XObject dictionary.
        if obj.get("Subtype") != "Image":
            return None

        # Only image streams have ICC pixel samples here.
        if obj.get("Subtype") != "Image":
            return None

        # This variant uses Flate compression only.
        if obj.get("Filter") not in ("FlateDecode", ["FlateDecode"]):
            return None

        # The ICC conversion expects eight-bit samples.
        if obj.get("BitsPerComponent") != 8:
            return None

        # Stencil samples represent coverage rather than ICC colors.
        if obj.get("ImageMask", False):
            return None

        # Explicit masks require separate processing.
        if obj.get("Mask") is not None:
            return None

        # Soft masks require separate processing.
        if obj.get("SMask") is not None:
            return None

        # Only default RGB decoding ranges are supported here.
        if obj.get("Decode") not in (None, [0, 1] * 3):
            return None

        space = obj.get("ColorSpace")
        # An ICCBased color space has two entries.
        if not isinstance(space, list) or len(space) != 2:
            return None

        # Only ICC profiles are handled by this decoder.
        if space[0] != "ICCBased":
            return None
        profile = space[1]
        # The ICC profile must be embedded in a stream.
        if not isinstance(profile, stream):
            return None

        # This variant supports three-component ICC profiles.
        if profile.get("N") != 3:
            return None

        # Only the default component ranges are supported here.
        if profile.get("Range") not in (None, [0, 1] * 3):
            return None

        size = FlateICCRGBImageDecoder.__get_pixel_dimensions(source=obj)
        if size is None:
            return None
        width, height = size
        pixels = width * height

        expected = pixels * 3
        samples = FlateICCRGBImageDecoder.__read_raw_or_flate(
            max_bytes=expected + 1, payload=source.get("Bytes"), source=obj
        )
        icc = FlateICCRGBImageDecoder.__read_raw_or_flate(
            max_bytes=4 * 1024 * 1024, payload=profile.get("Bytes"), source=profile
        )
        # The compressed image samples must have been decoded successfully.
        if samples is None:
            return None

        # The ICC profile must also have been decoded successfully.
        if icc is None:
            return None
        # Some corpus strips have one LF after the complete pixel data.
        if len(samples) == expected + 1 and samples[-1] == 0x0A:
            samples = samples[:-1]
        if len(samples) != expected:
            raise ValueError("Unexpected RGB sample count.")

        try:
            from PIL import ImageCms  # type: ignore[import-not-found]
        except ImportError:
            return None

        intents = {
            "RelativeColorimetric": ImageCms.Intent.RELATIVE_COLORIMETRIC,
            "AbsoluteColorimetric": ImageCms.Intent.ABSOLUTE_COLORIMETRIC,
            "Perceptual": ImageCms.Intent.PERCEPTUAL,
            "Saturation": ImageCms.Intent.SATURATION,
        }
        intent = intents.get(obj.get("Intent", "RelativeColorimetric"))
        if intent is None:
            return None

        try:
            with Image.frombytes("RGB", (width, height), samples) as image:
                with BytesIO(icc) as profile_file:
                    converted = ImageCms.profileToProfile(
                        image,
                        ImageCms.getOpenProfile(profile_file),
                        ImageCms.createProfile("sRGB"),
                        outputMode="RGB",
                        renderingIntent=intent,
                    )
                if converted is None:
                    return None
                with converted:
                    return converted.convert("RGBA")
        except ImageCms.PyCMSError as exc:
            raise ValueError("Could not apply the embedded RGB profile.") from exc

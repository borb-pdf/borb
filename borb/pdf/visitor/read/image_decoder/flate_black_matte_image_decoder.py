#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode 8-bit Flate RGB preblended against a black matte."""

from __future__ import annotations

import typing
from borb.pdf.primitives import stream

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]


class FlateBlackMatteImageDecoder:
    """Decode 8-bit Flate RGB preblended against a black matte."""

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
            data = FlateBlackMatteImageDecoder.__inflate_limited(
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
        """Decode 8-bit Flate RGB preblended against a black matte."""
        from borb.pdf.primitives import stream
        from PIL import Image  # type: ignore[import-not-found]

        obj = source
        if obj.get("Subtype") != "Image":
            return None
        mask = obj.get("SMask")
        # This variant requires a separate soft mask stream.
        if not isinstance(mask, stream):
            return None

        # Only a black matte is corrected by this decoder.
        if mask.get("Matte") != [0, 0, 0]:
            return None

        size = FlateBlackMatteImageDecoder.__get_pixel_dimensions(source=obj)
        if size is None:
            return None
        width, height = size
        pixels = width * height

        def read_plane(
            *, channels: int, payload: object, source: stream, space: str
        ) -> bytes | None:
            # Each plane must be an image XObject.
            if source.get("Subtype") != "Image":
                return None

            # This decoder expects Flate compression.
            if source.get("Filter") not in ("FlateDecode", ["FlateDecode"]):
                return None

            # The color space must match the requested plane.
            if source.get("ColorSpace") != space:
                return None

            # Both planes must use eight-bit samples.
            if source.get("BitsPerComponent") != 8:
                return None

            # The two planes must have matching pixel dimensions.
            if (source.get("Width"), source.get("Height")) != size:
                return None

            # Stencil coverage is not a continuous-opacity plane.
            if source.get("ImageMask", False):
                return None

            # Explicit masks are not supported in this path.
            if source.get("Mask") is not None:
                return None

            # Only the default decode ranges are supported.
            if source.get("Decode") not in (None, [0, 1] * channels):
                return None
            expected = pixels * channels
            return FlateBlackMatteImageDecoder.__read_raw_or_flate(
                exact_bytes=expected, max_bytes=expected, payload=payload, source=source
            )

        if mask.get("SMask") is not None:
            return None
        color = read_plane(
            channels=3, payload=source.get("Bytes"), source=obj, space="DeviceRGB"
        )
        alpha = read_plane(
            channels=1, payload=mask.get("Bytes"), source=mask, space="DeviceGray"
        )
        # The RGB plane must be decoded successfully.
        if color is None:
            return None

        # The grayscale opacity plane must be decoded successfully.
        if alpha is None:
            return None

        # A black matte stores RGB already multiplied by alpha.
        # RGBa -> RGBA undoes that multiplication before the sink composites.
        with Image.frombytes("RGB", size, color) as rgb:
            with Image.frombytes("L", size, alpha) as opacity:
                with Image.merge("RGBa", (*rgb.split(), opacity)) as premultiplied:
                    rgba = premultiplied.convert("RGBA")
                # RGB is undefined for alpha=0. Clear hidden colors before resizing.
                rgba.paste((0, 0, 0, 0), mask=opacity.point([255] + [0] * 255))
                return rgba

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode an unmasked, 8-bit Indexed image with a DeviceRGB palette."""

from __future__ import annotations

import typing
from borb.pdf.primitives import stream
from borb.pdf.visitor.read.compression.decode_stream import decode_stream

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]


class IndexedRGBImageDecoder:
    """Decode an unmasked, 8-bit Indexed image with a DeviceRGB palette."""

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
    def __read_indexed_palette(
        *, allow_other_filters: bool = False, expected_bytes: int, lookup: object
    ) -> bytes | None:
        """Read a palette from a stream, binary string, or hex string."""
        if isinstance(lookup, stream):
            data = IndexedRGBImageDecoder.__read_raw_or_flate(
                exact_bytes=expected_bytes,
                max_bytes=expected_bytes,
                payload=lookup.get("Bytes"),
                source=lookup,
            )
            if data is None and allow_other_filters:
                # The older Indexed CMYK path accepts other borb stream filters.
                data = decode_stream(lookup)["DecodedBytes"]
        elif isinstance(lookup, bytes):
            data = lookup
        elif isinstance(lookup, str):
            data = (
                lookup.encode("latin-1")
                if len(lookup) == expected_bytes
                else bytes.fromhex(lookup)
            )
        else:
            return None

        if data is not None and len(data) != expected_bytes:
            raise ValueError("Unexpected Indexed palette length.")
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
            data = IndexedRGBImageDecoder.__inflate_limited(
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
        """Decode an unmasked, 8-bit Indexed image with a DeviceRGB palette."""
        from PIL import Image  # type: ignore[import-not-found]

        obj = source
        # The image dictionary is required to load the palette.
        if obj.get("Subtype") != "Image":
            return None

        # Only image XObjects contain indexed samples.
        if obj.get("Subtype") != "Image":
            return None

        # This decoder expects byte-sized palette indices.
        if obj.get("BitsPerComponent") != 8:
            return None

        # Stencil coverage is handled separately.
        if obj.get("ImageMask", False):
            return None

        # An explicit mask requires another decoder.
        if obj.get("Mask") is not None:
            return None

        # A soft mask requires another decoder.
        if obj.get("SMask") is not None:
            return None

        # This variant expects the default index range.
        if obj.get("Decode") not in (None, [0, 255]):
            return None

        space = obj.get("ColorSpace")
        if not isinstance(space, list) or len(space) != 4:
            return None
        if space[:2] != ["Indexed", "DeviceRGB"]:
            return None
        hival, lookup = space[2:]
        if not isinstance(hival, int) or not 0 <= hival <= 255:
            return None

        size = IndexedRGBImageDecoder.__get_pixel_dimensions(source=obj)
        if size is None:
            return None
        width, height = size
        pixels = width * height

        palette_size = 3 * (hival + 1)
        palette = IndexedRGBImageDecoder.__read_indexed_palette(
            expected_bytes=palette_size, lookup=lookup
        )
        if palette is None:
            return None

        indices = IndexedRGBImageDecoder.__read_raw_or_flate(
            exact_bytes=pixels,
            max_bytes=pixels,
            payload=source.get("Bytes"),
            source=obj,
        )
        if indices is None:
            return None
        if hival < 255:
            indices = indices.translate(bytes(min(i, hival) for i in range(256)))

        with Image.frombytes("P", (width, height), indices) as image:
            image.putpalette(palette, rawmode="RGB")
            return image.convert("RGBA")

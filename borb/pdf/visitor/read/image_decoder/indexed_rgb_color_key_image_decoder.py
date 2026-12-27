#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode a packed Indexed RGB image with a color-key /Mask."""

from __future__ import annotations

import typing
from borb.pdf.primitives import stream
from borb.pdf.visitor.read.compression.decode_stream import decode_stream

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]


class IndexedRGBColorKeyImageDecoder:
    """Decode a packed Indexed RGB image with a color-key /Mask."""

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
            data = IndexedRGBColorKeyImageDecoder.__read_raw_or_flate(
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
            data = IndexedRGBColorKeyImageDecoder.__inflate_limited(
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
        """Decode a packed Indexed RGB image with a color-key /Mask."""
        from PIL import Image  # type: ignore[import-not-found]

        obj = source
        # The image dictionary is required to interpret the color key.
        if obj.get("Subtype") != "Image":
            return None

        # Only image XObjects contain indexed samples.
        if obj.get("Subtype") != "Image":
            return None

        # A stencil cannot use this palette decoder.
        if obj.get("ImageMask", False):
            return None

        # This path handles a color key, not a simultaneous soft mask.
        if obj.get("SMask") is not None:
            return None

        bits = obj.get("BitsPerComponent")
        if not isinstance(bits, int) or bits not in (1, 2, 4, 8):
            return None
        max_sample = (1 << bits) - 1
        mask = obj.get("Mask")
        if not isinstance(mask, list) or len(mask) != 2:
            return None
        lo, hi = mask
        if not isinstance(lo, int) or not isinstance(hi, int):
            return None
        if not 0 <= lo <= hi <= max_sample:
            return None
        if obj.get("Decode") not in (None, [0, max_sample]):
            return None

        space = obj.get("ColorSpace")
        if not isinstance(space, list) or len(space) != 4:
            return None
        if space[:2] != ["Indexed", "DeviceRGB"]:
            return None
        hival, lookup = space[2:]
        if not isinstance(hival, int) or not 0 <= hival <= 255:
            return None

        size = IndexedRGBColorKeyImageDecoder.__get_pixel_dimensions(source=obj)
        if size is None:
            return None
        width, height = size

        palette_length = 3 * (hival + 1)
        palette = IndexedRGBColorKeyImageDecoder.__read_indexed_palette(
            expected_bytes=palette_length, lookup=lookup
        )
        if palette is None:
            return None

        row_bytes = (width * bits + 7) // 8
        packed_size = row_bytes * height
        packed = IndexedRGBColorKeyImageDecoder.__read_raw_or_flate(
            exact_bytes=packed_size,
            max_bytes=packed_size,
            payload=source.get("Bytes"),
            source=obj,
        )
        if packed is None:
            return None
        raw_mode = "P" if bits == 8 else f"P;{bits}"
        with Image.frombytes("P", size, packed, "raw", raw_mode, row_bytes) as unpacked:
            indices = unpacked.tobytes()

        # Compare original sample indices, not the colors they map to.
        alpha = indices.translate(
            bytes(0 if lo <= i <= hi else 255 for i in range(256))
        )
        colors = indices.translate(bytes(min(i, hival) for i in range(256)))
        with Image.frombytes("P", size, colors) as indexed:
            indexed.putpalette(palette, rawmode="RGB")
            rgba = indexed.convert("RGBA")
        with Image.frombytes("L", size, alpha) as opacity:
            rgba.putalpha(opacity)
        return rgba

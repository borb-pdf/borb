#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode a Flate-compressed Indexed image with a DeviceCMYK palette."""

from __future__ import annotations

import typing
from borb.pdf.primitives import stream
from borb.pdf.visitor.read.compression.decode_stream import decode_stream

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]


class IndexedCMYKImageDecoder:
    """Decode a Flate-compressed Indexed image with a DeviceCMYK palette."""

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
            data = IndexedCMYKImageDecoder.__read_raw_or_flate(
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
            data = IndexedCMYKImageDecoder.__inflate_limited(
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
        """Decode a Flate-compressed Indexed image with a DeviceCMYK palette."""
        from PIL import Image  # type: ignore[import-not-found]

        xobject = source
        # An Indexed image requires its XObject dictionary.
        if xobject.get("Subtype") != "Image":
            return None

        # Other XObject subtypes cannot supply indexed pixels.
        if xobject.get("Subtype") != "Image":
            return None

        space = xobject.get("ColorSpace")
        # This CMYK palette path expects byte-sized indices.
        if xobject.get("BitsPerComponent") != 8:
            return None

        # An Indexed color space has four entries.
        if not isinstance(space, list) or len(space) != 4:
            return None

        # Only a DeviceCMYK base palette belongs to this decoder.
        if space[:2] != ["Indexed", "DeviceCMYK"]:
            return None

        # This path expects the default index range.
        if xobject.get("Decode") not in (None, [0, 255]):
            return None

        # Explicit masks require separate processing.
        if xobject.get("Mask") is not None:
            return None

        # Soft masks require separate processing.
        if xobject.get("SMask") is not None:
            return None

        hival, lookup = space[2:]
        # The largest valid palette index must be an integer.
        if not isinstance(hival, int):
            raise ValueError(f"Invalid indexed palette size: {hival!r}")

        # PDF Indexed palettes have at most 256 entries.
        if not 0 <= hival <= 255:
            raise ValueError(f"Invalid indexed palette size: {hival!r}")
        count = hival + 1
        palette_cmyk = IndexedCMYKImageDecoder.__read_indexed_palette(
            allow_other_filters=True, expected_bytes=4 * count, lookup=lookup
        )
        if palette_cmyk is None:
            return None
        palette_rgb = Image.frombytes("CMYK", (count, 1), palette_cmyk).convert("RGB")

        size = IndexedCMYKImageDecoder.__get_pixel_dimensions(source=xobject)
        if size is None:
            return None
        width, height = size
        pixels = width * height

        samples = IndexedCMYKImageDecoder.__read_raw_or_flate(
            exact_bytes=pixels,
            max_bytes=pixels,
            payload=source.get("Bytes"),
            source=xobject,
        )
        if samples is None:
            # Preserve the legacy decoder's other supported filter chains.
            samples = decode_stream(xobject)["DecodedBytes"]
        # There must be one index for every pixel.
        if len(samples) != pixels:
            raise ValueError("Invalid indexed image samples.")

        # No index may refer beyond the last palette entry.
        if max(samples) > hival:
            raise ValueError("Invalid indexed image samples.")
        indexed = Image.frombytes("P", (width, height), samples)
        indexed.putpalette(palette_rgb.tobytes())
        return indexed.convert("RGBA")

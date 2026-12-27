#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode a 1-bit Indexed RGB tile with a larger 1-bit soft mask."""

from __future__ import annotations

import typing
from borb.pdf.primitives import stream
from borb.pdf.visitor.read.compression.decode_stream import decode_stream

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]


class IndexedRGBSoftMaskImageDecoder:
    """Decode a 1-bit Indexed RGB tile with a larger 1-bit soft mask."""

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
            data = IndexedRGBSoftMaskImageDecoder.__read_raw_or_flate(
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
            data = IndexedRGBSoftMaskImageDecoder.__inflate_limited(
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
        """Decode a 1-bit Indexed RGB tile with a larger 1-bit soft mask."""
        from borb.pdf.primitives import stream
        from PIL import Image  # type: ignore[import-not-found]

        obj = source
        if obj.get("Subtype") != "Image":
            return None
        mask = obj.get("SMask")
        # This decoder requires a separate soft mask stream.
        if not isinstance(mask, stream):
            return None

        # The mask must provide grayscale coverage.
        if mask.get("ColorSpace") != "DeviceGray":
            return None

        # This variant cannot undo matte correction.
        if mask.get("Matte") is not None:
            return None

        # Nested soft masks are not supported here.
        if mask.get("SMask") is not None:
            return None

        # Only the two standard mask polarities are supported.
        if mask.get("Decode") not in (None, [0, 1], [1, 0]):
            return None

        space = obj.get("ColorSpace")
        # The palette requires a four-element Indexed color space.
        if not isinstance(space, list) or len(space) != 4:
            return None

        # This variant contains exactly two DeviceRGB palette entries.
        if space[:3] != ["Indexed", "DeviceRGB", 1]:
            return None

        # Only default index decoding is supported.
        if obj.get("Decode") not in (None, [0, 1]):
            return None

        size = IndexedRGBSoftMaskImageDecoder.__get_pixel_dimensions(source=obj)
        mask_size = IndexedRGBSoftMaskImageDecoder.__get_pixel_dimensions(source=mask)
        # The color tile needs valid pixel dimensions.
        if size is None:
            return None

        # The mask also needs valid pixel dimensions.
        if mask_size is None:
            return None
        if mask_size[0] < size[0] or mask_size[1] < size[1]:
            return None

        def read_plane(
            *, payload: object, size: tuple[int, int], source: stream
        ) -> bytes | None:
            # Each plane must be an image XObject.
            if source.get("Subtype") != "Image":
                return None

            # This variant contains one-bit samples.
            if source.get("BitsPerComponent") != 1:
                return None

            # The color tile and soft mask are not standalone stencils.
            if source.get("ImageMask", False):
                return None

            # This decoder expects no explicit mask on either plane.
            if source.get("Mask") is not None:
                return None
            width, height = size
            count = ((width + 7) // 8) * height
            return IndexedRGBSoftMaskImageDecoder.__read_raw_or_flate(
                exact_bytes=count, max_bytes=count, payload=payload, source=source
            )

        lookup = space[3]
        palette = IndexedRGBSoftMaskImageDecoder.__read_indexed_palette(
            expected_bytes=6, lookup=lookup
        )
        if palette is None:
            return None

        color = read_plane(payload=source.get("Bytes"), size=size, source=obj)
        alpha = read_plane(payload=mask.get("Bytes"), size=mask_size, source=mask)
        # The indexed color plane must be decoded successfully.
        if color is None:
            return None

        # The opacity plane must be decoded successfully.
        if alpha is None:
            return None

        with Image.frombytes("P", size, color, "raw", "P;1") as indexed:
            indexed.putpalette(palette, rawmode="RGB")
            with indexed.convert("RGB") as rgb:
                resample = (
                    Image.Resampling.BILINEAR
                    if obj.get("Interpolate", False)
                    else Image.Resampling.NEAREST
                )
                with rgb.resize(mask_size, resample=resample) as resized:
                    rgba = resized.convert("RGBA")

        with Image.frombytes("1", mask_size, alpha) as binary:
            with binary.convert("L") as opacity:
                if mask.get("Decode") == [1, 0]:
                    with opacity.point(list(range(255, -1, -1))) as inverted:
                        rgba.putalpha(inverted)
                else:
                    rgba.putalpha(opacity)
        return rgba

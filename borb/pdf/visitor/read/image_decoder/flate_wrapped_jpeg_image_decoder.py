#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode an unmasked RGB JPEG wrapped in Flate."""

from __future__ import annotations

import typing

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]
    from borb.pdf.primitives import stream


class FlateWrappedJPEGImageDecoder:
    """Decode an unmasked RGB JPEG wrapped in Flate."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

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
        """Decode an unmasked RGB JPEG wrapped in Flate."""
        from io import BytesIO
        from PIL import Image  # type: ignore[import-not-found]

        obj = source
        # The wrapped JPEG needs its XObject dictionary.
        if obj.get("Subtype") != "Image":
            return None

        # The stream must contain an image.
        if obj.get("Subtype") != "Image":
            return None

        # This path removes Flate compression before reading JPEG data.
        if obj.get("Filter") != ["FlateDecode", "DCTDecode"]:
            return None

        # Only DeviceRGB JPEGs are supported here.
        if obj.get("ColorSpace") != "DeviceRGB":
            return None

        # The expected JPEG sample depth is eight bits.
        if obj.get("BitsPerComponent") != 8:
            return None

        # Stencils use separate decoders.
        if obj.get("ImageMask", False):
            return None

        # Explicit masks must be handled separately.
        if obj.get("Mask") is not None:
            return None

        # Soft masks must be handled separately.
        if obj.get("SMask") is not None:
            return None

        # Only the default RGB decode ranges are supported here.
        if obj.get("Decode") not in (None, [0, 1] * 3):
            return None

        params = obj.get("DecodeParms")
        if params is not None:
            # Each of the two stream filters must have a corresponding parameter entry.
            if not isinstance(params, list) or len(params) != 2:
                return None
            flate, dct = params
            # The outer Flate filter must not transform the JPEG byte stream.
            if flate is not None:
                if not isinstance(flate, dict):
                    return None
                if flate.get("Predictor", 1) != 1:
                    return None

            # The JPEG must not require an extra PDF color transform.
            if dct is not None:
                if not isinstance(dct, dict):
                    return None
                if dct.get("ColorTransform") is not None:
                    return None

        payload = source.get("Bytes")
        if not isinstance(payload, (bytes, bytearray)):
            return None

        # Strip only the outer filter; Pillow decodes the resulting JPEG.
        jpeg = FlateWrappedJPEGImageDecoder.__inflate_limited(
            max_bytes=64 * 1024 * 1024, payload=payload
        )

        with Image.open(BytesIO(jpeg), formats=("JPEG",)) as image:
            # The JPEG must decode to three RGB channels.
            if image.mode != "RGB":
                raise ValueError(
                    "Wrapped JPEG does not match the PDF image dictionary."
                )

            # The decoded dimensions must agree with the image dictionary.
            if image.size != (obj.get("Width"), obj.get("Height")):
                raise ValueError(
                    "Wrapped JPEG does not match the PDF image dictionary."
                )
            image.load()
            return image.convert("RGBA")

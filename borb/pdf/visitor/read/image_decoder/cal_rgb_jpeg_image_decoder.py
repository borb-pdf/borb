#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode an ASCII85-wrapped CalRGB JPEG using its calibration."""

from __future__ import annotations

import typing
from borb.pdf.visitor.read.image_decoder.image_color_space import ImageColorSpace

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]
    from borb.pdf.primitives import stream


class CalRGBJPEGImageDecoder:
    """Decode an ASCII85-wrapped CalRGB JPEG using its calibration."""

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
    def __read_ascii85_payload(*, payload: object) -> bytes:
        """Remove an ASCII85 wrapper from a PDF stream."""
        from borb.pdf.visitor.read.compression.ascii85_decode import ASCII85Decode

        # ASCII85 decoding requires binary data.
        if not isinstance(payload, (bytes, bytearray)):
            raise ValueError("Invalid ASCII85 payload.")

        # An empty payload cannot represent a wrapped image.
        if not payload:
            raise ValueError("Invalid ASCII85 payload.")
        try:
            return ASCII85Decode.decode(bytes(payload))
        except (ValueError, IndexError) as error:
            raise ValueError("Invalid ASCII85 payload.") from error

    #
    # PUBLIC
    #

    @staticmethod
    def decode(source: stream) -> typing.Optional[PILImage]:
        """Decode an ASCII85-wrapped CalRGB JPEG using its calibration."""
        from io import BytesIO
        from PIL import Image  # type: ignore[import-not-found]

        # Without an image XObject there are no PDF decoding parameters.
        if source.get("Subtype") != "Image":
            return None

        # This decoder handles JPEG data wrapped in ASCII85.
        if source.get("Filter") != ["ASCII85Decode", "DCTDecode"]:
            return None

        # CalRGB conversion here expects eight-bit samples.
        if source.get("BitsPerComponent") != 8:
            return None

        # A stencil describes coverage rather than RGB samples.
        if source.get("ImageMask", False):
            return None

        # Explicit masks require a different decoder.
        if source.get("Mask") is not None:
            return None

        # Soft masks require a different decoder.
        if source.get("SMask") is not None:
            return None

        # Only the default RGB sample ranges are supported here.
        if source.get("Decode") not in (None, [0, 1] * 3):
            return None
        space = source.get("ColorSpace")
        # CalRGB is represented by a two-element color space array.
        if not isinstance(space, list) or len(space) != 2:
            return None

        # Other color spaces require a different conversion.
        if space[0] != "CalRGB":
            return None
        size = CalRGBJPEGImageDecoder.__get_pixel_dimensions(source=source)
        if size is None:
            return None
        payload = CalRGBJPEGImageDecoder.__read_ascii85_payload(
            payload=source.get("Bytes")
        )
        with Image.open(BytesIO(payload), formats=("JPEG",)) as image:
            # The JPEG must yield three color channels for CalRGB conversion.
            if image.mode != "RGB":
                return None

            # Its pixel dimensions must agree with the PDF dictionary.
            if image.size != size:
                return None
            return ImageColorSpace.get_color_image(
                data=image.tobytes(), size=size, space=space
            )

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode a raw or Flate stencil to black pixels and coverage alpha."""

from __future__ import annotations

import typing
from borb.pdf.visitor.read.image_decoder.image_samples import ImageSamples

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]
    from borb.pdf.primitives import stream


class FlateStencilDecoder:
    """Decode a raw or Flate stencil to black pixels and coverage alpha."""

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
    def __get_stencil_alpha(*, source: stream, payload: object) -> typing.Any:
        """Decode a packed one-bit stencil into an alpha mask."""
        from PIL import Image  # type: ignore[import-not-found]

        size = FlateStencilDecoder.__get_pixel_dimensions(source=source)
        # Unpacking the stencil requires valid dimensions.
        if size is None:
            raise ValueError("Unsupported image stencil.")

        # Only image masks represent stencil coverage.
        if not source.get("ImageMask", False):
            raise ValueError("Unsupported image stencil.")

        # Each coverage sample must be one bit.
        if source.get("BitsPerComponent", 1) != 1:
            raise ValueError("Unsupported image stencil.")

        # A stencil with an additional soft mask is not supported here.
        if source.get("SMask") is not None:
            raise ValueError("Unsupported image stencil.")

        # A stencil with an additional explicit mask is not supported here.
        if source.get("Mask") is not None:
            raise ValueError("Unsupported image stencil.")

        # Only the two standard stencil polarities are supported.
        if source.get("Decode") not in (None, [0, 1], [1, 0]):
            raise ValueError("Unsupported image stencil.")
        # Some writers append a line ending after the packed stencil rows.
        # Accept that exact padding, but not additional sample data.
        samples = ImageSamples.get_samples(
            allow_trailing_eol=True,
            bits=1,
            channels=1,
            height=size[1],
            payload=payload,
            source=source,
            width=size[0],
        )
        data = ImageSamples.get_scaled_samples(
            bits=1, channels=1, data=samples, decode=source.get("Decode")
        )
        return Image.frombytes("L", size, data.translate(bytes(range(255, -1, -1))))

    #
    # PUBLIC
    #

    @staticmethod
    def decode(source: stream) -> typing.Optional[PILImage]:
        """Decode a raw or Flate stencil to black pixels and coverage alpha."""
        from PIL import Image  # type: ignore[import-not-found]

        # A stencil requires an image XObject dictionary.
        if source.get("Subtype") != "Image":
            return None

        # Ordinary images are handled by the sample decoders.
        if not source.get("ImageMask", False):
            return None

        # This decoder accepts uncompressed or Flate-compressed stencil data.
        if source.get("Filter") not in (None, "FlateDecode", ["FlateDecode"]):
            return None
        with FlateStencilDecoder.__get_stencil_alpha(
            source=source, payload=source.get("Bytes")
        ) as alpha:
            image = Image.new("RGBA", alpha.size, (0, 0, 0, 0))
            image.putalpha(alpha)
            return image

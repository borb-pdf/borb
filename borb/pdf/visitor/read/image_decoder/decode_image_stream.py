#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode PDF image streams through independent format-specific decoders."""

from __future__ import annotations

import typing
import zlib

from borb.pdf.visitor.read.image_decoder.standalone_image_decoder import (
    StandaloneImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.repaired_jpx_image_decoder import (
    RepairedJPXImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.flate_image_decoder import FlateImageDecoder
from borb.pdf.visitor.read.image_decoder.flate_black_matte_image_decoder import (
    FlateBlackMatteImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.png_predictor_image_decoder import (
    PNGPredictorImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.flate_soft_mask_image_decoder import (
    FlateSoftMaskImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.indexed_cmyk_image_decoder import (
    IndexedCMYKImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.ccitt_group4_image_decoder import (
    CCITTGroup4ImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.indexed_rgb_image_decoder import (
    IndexedRGBImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.flate_icc_rgb_image_decoder import (
    FlateICCRGBImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.flate_wrapped_jpeg_image_decoder import (
    FlateWrappedJPEGImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.indexed_rgb_color_key_image_decoder import (
    IndexedRGBColorKeyImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.indexed_rgb_soft_mask_image_decoder import (
    IndexedRGBSoftMaskImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.extended_indexed_image_decoder import (
    ExtendedIndexedImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.extended_sample_image_decoder import (
    ExtendedSampleImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.cal_rgb_jpeg_image_decoder import (
    CalRGBJPEGImageDecoder,
)
from borb.pdf.visitor.read.image_decoder.ccitt_group4_stencil_decoder import (
    CCITTGroup4StencilDecoder,
)
from borb.pdf.visitor.read.image_decoder.flate_stencil_decoder import (
    FlateStencilDecoder,
)

from borb.pdf.visitor.read.image_decoder.jpeg_image_decoder import JPEGImageDecoder

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]
    from borb.pdf.primitives import stream


# The first 500 eligible corpus PDFs were used to measure decoder frequency.
# Cheap stencil, ICC and predictor checks avoid unnecessary Pillow probes.
# Keep specialized sample and palette decoders ahead of their general fallbacks.
DECODERS = (
    FlateStencilDecoder,
    FlateICCRGBImageDecoder,
    PNGPredictorImageDecoder,
    JPEGImageDecoder,
    StandaloneImageDecoder,
    IndexedCMYKImageDecoder,
    FlateBlackMatteImageDecoder,
    FlateImageDecoder,
    FlateSoftMaskImageDecoder,
    ExtendedSampleImageDecoder,
    IndexedRGBSoftMaskImageDecoder,
    IndexedRGBImageDecoder,
    IndexedRGBColorKeyImageDecoder,
    ExtendedIndexedImageDecoder,
    CCITTGroup4ImageDecoder,
    CCITTGroup4StencilDecoder,
    RepairedJPXImageDecoder,
    CalRGBJPEGImageDecoder,
    FlateWrappedJPEGImageDecoder,
)


#
# CONSTRUCTOR
#

#
# PRIVATE
#

#
# PUBLIC
#


def decode_image_stream(stream_to_decode: stream) -> PILImage:
    """Return a new Pillow RGBA image from a PDF image stream.

    :param stream_to_decode: Stream containing image metadata and encoded bytes.
    :raises ImportError: If Pillow is not installed.
    :raises PIL.UnidentifiedImageError: If no decoder accepts the image.
    """
    from PIL import UnidentifiedImageError  # type: ignore[import-not-found]

    # Every decoder expects the original binary image payload.
    if not isinstance(stream_to_decode.get("Bytes"), (bytes, bytearray)):
        raise UnidentifiedImageError("The image payload must be bytes or a bytearray.")

    for decoder in DECODERS:
        try:
            image = decoder.decode(stream_to_decode)
        except (OSError, ValueError, zlib.error):
            # A decoder may reject invalid or unsupported samples.
            continue

        # None means this decoder does not support the image variant.
        if image is None:
            continue
        return image

    raise UnidentifiedImageError(
        "Could not decode the PDF image with the available decoders."
    )

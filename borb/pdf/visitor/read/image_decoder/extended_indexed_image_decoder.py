#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode packed Indexed samples, including ICCBased and CalRGB palettes."""

from __future__ import annotations

import typing
from borb.pdf.primitives import stream
from borb.pdf.visitor.read.image_decoder.ccitt_group4_bitmap import CCITTGroup4Bitmap
from borb.pdf.visitor.read.image_decoder.image_color_space import ImageColorSpace
from borb.pdf.visitor.read.image_decoder.image_samples import ImageSamples

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]


class ExtendedIndexedImageDecoder:
    """Decode packed Indexed samples, including ICCBased and CalRGB palettes."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __get_alpha(*, source: stream, size: tuple[int, int]) -> typing.Any:
        """Decode an explicit stencil or a grayscale soft mask."""
        from io import BytesIO
        from PIL import Image  # type: ignore[import-not-found]

        mask = source.get("SMask")
        if mask is not None:
            # A soft mask must be an image stream.
            if not isinstance(mask, stream):
                raise ValueError("Unsupported soft mask.")

            # Soft-mask samples represent grayscale opacity.
            if mask.get("ColorSpace") != "DeviceGray":
                raise ValueError("Unsupported soft mask.")

            # Matte correction is not implemented by this mask decoder.
            if mask.get("Matte") is not None:
                raise ValueError("Unsupported soft mask.")

            # A mask with another soft mask is not supported here.
            if mask.get("SMask") is not None:
                raise ValueError("Unsupported soft mask.")

            # A mask with an explicit mask is not supported here.
            if mask.get("Mask") is not None:
                raise ValueError("Unsupported soft mask.")

            # A stencil is not a continuous-opacity soft mask.
            if mask.get("ImageMask", False):
                raise ValueError("Unsupported soft mask.")
            # Decode the mask on its own sample grid before resizing it.
            mask_size = ExtendedIndexedImageDecoder.__get_pixel_dimensions(source=mask)
            if mask_size is None:
                raise ValueError("Invalid soft mask dimensions.")

            # Only the standard PDF sample depths are supported.
            bits = mask.get("BitsPerComponent")
            if bits not in (1, 2, 4, 8, 16):
                raise ValueError("Unsupported soft mask bit depth.")
            if mask.get("Filter") in ("DCTDecode", ["DCTDecode"]):
                payload = mask.get("Bytes")
                # This JPEG mask decoder requires eight-bit grayscale samples.
                if bits != 8:
                    raise ValueError("Unsupported JPEG soft mask.")

                # Additional JPEG decoding parameters are not supported here.
                if mask.get("DecodeParms") not in (None, {}, [None]):
                    raise ValueError("Unsupported JPEG soft mask.")

                # Pillow needs the compressed bytes.
                if not isinstance(payload, (bytes, bytearray)):
                    raise ValueError("Unsupported JPEG soft mask.")
                with Image.open(BytesIO(payload), formats=("JPEG",)) as jpeg:
                    # The JPEG must contain grayscale samples.
                    if jpeg.mode != "L":
                        raise ValueError(
                            "JPEG soft mask dimensions or mode do not match."
                        )

                    # The decoded JPEG must match the declared mask dimensions.
                    if jpeg.size != mask_size:
                        raise ValueError(
                            "JPEG soft mask dimensions or mode do not match."
                        )
                    samples = jpeg.tobytes()
            else:
                samples = ExtendedIndexedImageDecoder.__read_soft_mask_samples(
                    bits=bits, size=mask_size, source=mask
                )
            data = ImageSamples.get_scaled_samples(
                bits=bits, channels=1, data=samples, decode=mask.get("Decode")
            )
            alpha = Image.frombytes("L", mask_size, data)
            if mask_size == size:
                return alpha

            # PDF soft masks occupy the same image space even when their
            # sample dimensions differ. Resample to the color image's grid.
            resampling = Image.Resampling.NEAREST
            if mask.get("Interpolate", False):
                resampling = Image.Resampling.BILINEAR
            with alpha:
                return alpha.resize(size, resample=resampling)

        mask = source.get("Mask")
        if mask is None:
            return None
        # An explicit image mask must be a stream.
        if not isinstance(mask, stream):
            raise ValueError("Unsupported explicit mask.")

        # This decoder expects the mask and image to share a pixel grid.
        if ExtendedIndexedImageDecoder.__get_pixel_dimensions(source=mask) != size:
            raise ValueError("Unsupported explicit mask.")
        if mask.get("Filter") in (None, "FlateDecode", ["FlateDecode"]):
            return ExtendedIndexedImageDecoder.__get_stencil_alpha(
                source=mask, payload=mask.get("Bytes")
            )
        bitmap = CCITTGroup4Bitmap.get_bitmap(
            payload=mask.get("Bytes"), source=mask, stencil=True
        )
        if bitmap is None:
            raise ValueError("Unsupported explicit mask.")
        with bitmap:
            with bitmap.convert("L") as gray:
                return gray.point(list(range(255, -1, -1)))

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

        size = ExtendedIndexedImageDecoder.__get_pixel_dimensions(source=source)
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
    def __read_soft_mask_samples(
        *, bits: int, size: tuple[int, int], source: stream
    ) -> bytes:
        """Read a grayscale mask, honoring its declared sample dimensions."""
        payload = source.get("Bytes")
        try:
            return ImageSamples.get_samples(
                bits=bits,
                channels=1,
                height=size[1],
                payload=payload,
                source=source,
                width=size[0],
            )
        except ValueError:
            # Some malformed 8-bit masks contain exactly twice their declared
            # sample count. Honor the declared depth and consume only the
            # samples belonging to the image, as conventional PDF readers do.
            if bits != 8:
                raise

            # This repair is only for a single Flate-compressed mask.
            if source.get("Filter") not in ("FlateDecode", ["FlateDecode"]):
                raise

            # A predictor may change row layout, so do not truncate its data.
            if source.get("DecodeParms") not in (None, {}, [None]):
                raise

            # Reinflate only a valid compressed byte sequence.
            if not isinstance(payload, (bytes, bytearray)):
                raise
            expected = size[0] * size[1]
            data = ExtendedIndexedImageDecoder.__inflate_limited(
                max_bytes=2 * expected, payload=payload
            )
            # Reject other size mismatches rather than guessing how to repair them.
            if len(data) != 2 * expected:
                raise
            return data[:expected]

    #
    # PUBLIC
    #

    @staticmethod
    def decode(source: stream) -> typing.Optional[PILImage]:
        """Decode packed Indexed samples, including ICCBased and CalRGB palettes."""
        from PIL import Image  # type: ignore[import-not-found]
        from borb.pdf.primitives import hexstr

        # An indexed image requires its XObject dictionary.
        if source.get("Subtype") != "Image":
            return None

        # Stencils use their own coverage decoder.
        if source.get("ImageMask", False):
            return None
        space = source.get("ColorSpace")
        bits = source.get("BitsPerComponent")
        # An Indexed color space must contain four entries.
        if not isinstance(space, list) or len(space) != 4:
            return None

        # This decoder requires an Indexed palette.
        if space[0] != "Indexed":
            return None

        # This decoder supports indices packed into one, two, four or eight bits.
        if bits not in (1, 2, 4, 8):
            return None
        base, hival, lookup = space[1:]
        channels = ImageColorSpace.get_color_channels(base)
        size = ExtendedIndexedImageDecoder.__get_pixel_dimensions(source=source)
        # The palette base color space must have a known channel count.
        if channels is None:
            return None

        # The image must have valid pixel dimensions.
        if size is None:
            return None

        # The highest palette index must be an integer.
        if not isinstance(hival, int):
            return None

        # PDF Indexed palettes contain at most 256 entries.
        if not 0 <= hival <= 255:
            return None
        max_value = (1 << bits) - 1
        decode = source.get("Decode", [0, max_value])
        if decode not in ([0, max_value], [max_value, 0]):
            return None
        if isinstance(lookup, stream):
            palette = ImageSamples.get_samples(
                allow_trailing_eol=True,
                bits=8,
                channels=channels,
                height=1,
                payload=lookup.get("Bytes"),
                source=lookup,
                width=hival + 1,
            )
        elif isinstance(lookup, hexstr):
            palette = lookup.to_bytes()
        elif isinstance(lookup, str):
            palette = lookup.encode("latin-1")
        elif isinstance(lookup, (bytes, bytearray)):
            palette = bytes(lookup)
        else:
            return None
        if len(palette) != (hival + 1) * channels:
            return None
        palette_image = ImageColorSpace.get_color_image(
            data=palette,
            intent=source.get("Intent", "RelativeColorimetric"),
            size=(hival + 1, 1),
            space=base,
        )
        if palette_image is None:
            return None
        with palette_image:
            with palette_image.convert("RGB") as rgb:
                colors = rgb.tobytes()

        indices = ImageSamples.get_samples(
            bits=bits,
            channels=1,
            height=size[1],
            payload=source.get("Bytes"),
            source=source,
            width=size[0],
        )
        if decode == [max_value, 0]:
            indices = bytes(max_value - i for i in indices)
        indices = indices.translate(bytes(min(i, hival) for i in range(256)))

        with Image.frombytes("P", size, indices) as indexed:
            indexed.putpalette(colors, rawmode="RGB")
            result = indexed.convert("RGBA")
        alpha = ExtendedIndexedImageDecoder.__get_alpha(source=source, size=size)
        if alpha is not None:
            with alpha:
                result.putalpha(alpha)
        return result

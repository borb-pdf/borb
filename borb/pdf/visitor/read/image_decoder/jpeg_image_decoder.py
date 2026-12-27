#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode JPEG samples using the PDF image dictionary."""

from __future__ import annotations

import typing
from borb.pdf.primitives import stream
from borb.pdf.visitor.read.image_decoder.ccitt_group4_bitmap import CCITTGroup4Bitmap
from borb.pdf.visitor.read.image_decoder.image_color_space import ImageColorSpace
from borb.pdf.visitor.read.image_decoder.image_samples import ImageSamples

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]


class JPEGImageDecoder:
    """Decode DCT-compressed PDF images, including color mapping and masks."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __get_alpha(
        *, channels: int, data: bytes, size: tuple[int, int], source: stream
    ) -> typing.Any:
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
            mask_size = JPEGImageDecoder.__get_pixel_dimensions(source=mask)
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

                # A grayscale JPEG has no inter-component color transform.
                if JPEGImageDecoder.__get_decode_parameters(mask) is None:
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
                samples = JPEGImageDecoder.__read_soft_mask_samples(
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
        # Color-key ranges describe transparent original samples, before Decode.
        if isinstance(mask, list):
            if len(mask) != channels * 2:
                raise ValueError("Invalid JPEG color-key mask.")
            if not all(isinstance(value, int) and 0 <= value <= 255 for value in mask):
                raise ValueError("Invalid JPEG color-key mask.")
            if any(mask[i] > mask[i + 1] for i in range(0, len(mask), 2)):
                raise ValueError("Invalid JPEG color-key mask.")
            alpha_bytes = bytes(
                (
                    0
                    if all(
                        mask[2 * c] <= data[offset + c] <= mask[2 * c + 1]
                        for c in range(channels)
                    )
                    else 255
                )
                for offset in range(0, len(data), channels)
            )
            return Image.frombytes("L", size, alpha_bytes)

        # An explicit image mask must be a stream.
        if not isinstance(mask, stream):
            raise ValueError("Unsupported explicit mask.")

        # This decoder expects the mask and image to share a pixel grid.
        if JPEGImageDecoder.__get_pixel_dimensions(source=mask) != size:
            raise ValueError("Unsupported explicit mask.")
        if mask.get("Filter") in (None, "FlateDecode", ["FlateDecode"]):
            return JPEGImageDecoder.__get_stencil_alpha(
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
    def __get_decode_parameters(source: stream) -> typing.Optional[dict]:
        """Return the parameters for the single DCT filter."""
        params = source.get("DecodeParms")
        if isinstance(params, list):
            if len(params) != 1:
                return None
            params = params[0]
        if params is None:
            return {}
        if not isinstance(params, dict):
            return None
        return params

    @staticmethod
    def __get_decoding_payload(
        *, payload: bytes, transform: int, add_adobe_marker: bool
    ) -> bytes:
        """Supply the PDF color transform to libjpeg without changing its samples."""
        # Adobe APP14 is a metadata segment. Its last byte denotes the color
        # transform: 0 is none, 1 is YCbCr, and 2 is YCCK.
        marker = b"\xff\xee\x00\x0eAdobe\x00\x64\x00\x00\x00\x00" + bytes([transform])
        encoded = bytearray(payload[:2])
        if add_adobe_marker:
            encoded.extend(marker)

        # A conflicting JFIF APP0 marker can make libjpeg prefer YCbCr over
        # the PDF transform. Remove just that marker in the decoding copy.
        # All compressed scan data, tables and unrelated markers stay intact.
        offset = 2
        while offset < len(payload):
            start = offset
            if payload[offset] != 255:
                raise ValueError("Invalid JPEG marker.")
            while offset < len(payload) and payload[offset] == 255:
                offset += 1
            if offset >= len(payload):
                raise ValueError("Incomplete JPEG marker.")
            kind = payload[offset]
            offset += 1
            if kind in (0xDA, 0xD9):
                encoded.extend(payload[start:])
                return bytes(encoded)
            if kind == 0x01 or 0xD0 <= kind <= 0xD7:
                encoded.extend(payload[start:offset])
                continue
            if offset + 2 > len(payload):
                raise ValueError("Incomplete JPEG segment.")
            length = int.from_bytes(payload[offset : offset + 2], "big")
            end = offset + length
            if length < 2 or end > len(payload):
                raise ValueError("Invalid JPEG segment length.")
            if (
                kind == 0xE0
                and transform == 0
                and payload[offset + 2 : offset + 7] == b"JFIF\x00"
            ):
                offset = end
                continue
            encoded.extend(payload[start:end])
            offset = end
        raise ValueError("Missing JPEG scan.")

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

        size = JPEGImageDecoder.__get_pixel_dimensions(source=source)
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
    def __get_unmatted_samples(
        *, alpha: PILImage, channels: int, data: bytes, matte: object
    ) -> bytes:
        """Undo soft-mask preblending in the original PDF color space."""
        if not isinstance(matte, list) or len(matte) != channels:
            raise ValueError("Invalid JPEG soft-mask matte.")
        if not all(
            isinstance(value, (int, float)) and 0 <= value <= 1 for value in matte
        ):
            raise ValueError("Unsupported JPEG soft-mask matte.")
        result = bytearray(data)
        matte_bytes = [value * 255 for value in matte]
        for pixel, opacity in enumerate(alpha.tobytes()):
            if opacity == 255:
                continue
            if opacity == 0:
                # The color of a fully transparent pixel has no visible effect.
                continue
            for channel in range(channels):
                offset = pixel * channels + channel
                value = (
                    data[offset] * 255 - matte_bytes[channel] * (255 - opacity)
                ) / opacity
                result[offset] = round(max(0, min(255, value)))
        return bytes(result)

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
            data = JPEGImageDecoder.__inflate_limited(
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
        """Decode a single DCT filter using the PDF color and mask metadata."""
        # Standalone images without a PDF dictionary use the standalone decoder.
        if source.get("Subtype") != "Image":
            return None

        # Other filters, including wrapped JPEGs, have their own decoders.
        if source.get("Filter") not in ("DCTDecode", ["DCTDecode"]):
            return None

        # This decoder works with eight-bit continuous-tone JPEG samples.
        if source.get("BitsPerComponent") != 8:
            return None

        # A JPEG cannot represent the one-bit stencil encoding.
        if source.get("ImageMask", False):
            return None

        from io import BytesIO
        from PIL import Image  # type: ignore[import-not-found]

        space = source.get("ColorSpace")
        channels = ImageColorSpace.get_color_channels(space)
        if channels not in (1, 3, 4):
            return None
        size = JPEGImageDecoder.__get_pixel_dimensions(source=source)
        if size is None:
            return None

        params = JPEGImageDecoder.__get_decode_parameters(source)
        if params is None:
            return None

        payload = source.get("Bytes")
        if not isinstance(payload, (bytes, bytearray)):
            return None
        mode = {1: "L", 3: "RGB", 4: "CMYK"}[channels]

        # An Adobe APP14 marker takes precedence over PDF ColorTransform.
        # Without it, PDF defaults to YCbCr for three components and no
        # transform for other component counts (PDF 1.7, Table 3.11).
        with Image.open(BytesIO(payload), formats=("JPEG",)) as original:
            if original.size != size:
                return None
            if original.mode != mode:
                return None
            adobe = original.info.get("adobe_transform")
            jfif = original.info.get("jfif") is not None
            transform = adobe
            add_adobe_marker = False
            if adobe is None and channels > 1:
                requested = params.get("ColorTransform", int(channels == 3))
                if requested not in (0, 1):
                    return None
                transform = requested
                if channels == 4 and requested == 1:
                    transform = 2
                # libjpeg already assumes YCbCr for JFIF and CMYK for
                # four components without an Adobe marker.
                add_adobe_marker = not (channels == 3 and jfif and transform == 1)
                if channels == 4 and transform == 0:
                    add_adobe_marker = False

            # Do not let a conflicting JFIF marker override the PDF/Adobe transform.
            if add_adobe_marker or (channels == 3 and jfif and transform == 0):
                if not isinstance(transform, int):
                    return None
                adjusted = JPEGImageDecoder.__get_decoding_payload(
                    payload=bytes(payload),
                    transform=transform,
                    add_adobe_marker=add_adobe_marker,
                )
                with Image.open(BytesIO(adjusted), formats=("JPEG",)) as jpeg:
                    data = jpeg.tobytes()
            else:
                data = original.tobytes()

        # Pillow applies the Adobe CMYK polarity convention to every four-
        # component JPEG. Undo that inversion before applying the PDF Decode
        # array. A reversed PDF Decode array will invert those samples again.
        if channels == 4:
            data = data.translate(bytes(range(255, -1, -1)))

        # Alpha color-key masks compare raw sample values, not mapped colors.
        alpha = JPEGImageDecoder.__get_alpha(
            channels=channels, data=data, size=size, source=source
        )
        try:
            decode = source.get("Decode")
            if decode == [1, 0] * channels:
                # Avoid a Python loop for the common fully reversed range.
                data = data.translate(bytes(range(255, -1, -1)))
            else:
                data = ImageSamples.get_scaled_samples(
                    bits=8, channels=channels, data=data, decode=decode
                )

            # Soft-mask Matte refers to the decoded source color components,
            # before conversion to the output RGB color space.
            mask = source.get("SMask")
            if alpha is not None and isinstance(mask, stream):
                matte = mask.get("Matte")
                if matte is not None:
                    data = JPEGImageDecoder.__get_unmatted_samples(
                        alpha=alpha, channels=channels, data=data, matte=matte
                    )

            result = ImageColorSpace.get_color_image(
                data=data,
                intent=source.get("Intent", "RelativeColorimetric"),
                size=size,
                space=space,
            )
            if result is None:
                return None
            if alpha is not None:
                result.putalpha(alpha)
            return result
        finally:
            if alpha is not None:
                alpha.close()

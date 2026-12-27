#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'ID' PDF operator."""

from __future__ import annotations

import base64
import typing
import zlib

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType, stream
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorID(Operator):
    """Handle the binary data following the ID inline image marker."""

    __WHITE = b"\x00\t\n\x0c\r "
    __MAX_INFLATED_BYTES = 64 * 1024 * 1024

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __get_ascii_bytes(*, data: bytes, filter_name: str) -> bytes:
        """Decode a terminated ASCII image payload."""
        if filter_name == "ASCII85Decode":
            return base64.a85decode(data[:-2], ignorechars=OperatorID.__WHITE)
        digits = data[:-1].translate(None, OperatorID.__WHITE)
        return bytes.fromhex((digits + b"0" * (len(digits) % 2)).decode("ascii"))

    @staticmethod
    def __get_flate_end(*, data: bytes, offset: int, output_limit: int) -> int:
        """Find a zlib stream's end without inflating the rest of the page."""
        decoder = zlib.decompressobj()
        try:
            while offset < len(data):
                chunk = data[offset : offset + 8192]
                output_limit -= len(decoder.decompress(chunk, output_limit + 1))
                if output_limit < 0:
                    raise ValueError("Inline image exceeds the Flate output limit.")
                offset += len(chunk)
                if decoder.eof:
                    return offset - len(decoder.unused_data)
        except zlib.error as error:
            raise ValueError("Invalid Flate inline image data.") from error
        raise ValueError("Incomplete Flate inline image data.")

    @staticmethod
    def __get_jpeg_end(*, data: bytes, offset: int) -> int:
        """Read JPEG marker lengths and skip byte stuffing within scan data."""
        if data[offset : offset + 2] != b"\xff\xd8":
            raise ValueError("Missing JPEG start marker in inline image.")
        offset += 2
        in_scan = False

        while offset < len(data):
            if in_scan:
                offset = data.find(b"\xff", offset)
                if offset == -1:
                    break
            elif data[offset] != 0xFF:
                break

            while offset < len(data) and data[offset] == 0xFF:
                offset += 1
            if offset == len(data):
                break

            marker = data[offset]
            offset += 1
            if in_scan:
                # A stuffed FF 00 byte inside scan data is not a marker.
                if marker == 0:
                    continue

                # Restart markers have no length or payload.
                if 0xD0 <= marker <= 0xD7:
                    continue

            # EOI identifies the exact end of the embedded JPEG.
            if marker == 0xD9:
                return offset
            if marker == 0x01:  # TEM is a standalone marker.
                continue
            length = int.from_bytes(data[offset : offset + 2], "big")
            if length < 2:
                break
            offset += length
            in_scan = marker == 0xDA

        raise ValueError("Incomplete JPEG inline image data.")

    @staticmethod
    def __get_png(
        *, bits: int, channels: int, data: bytes, height: int, width: int
    ) -> bytes:
        """Put PNG-predicted Flate bytes in an IDAT chunk without inflating them."""
        return (
            b"\x89PNG\r\n\x1a\n"
            + OperatorID.__get_png_chunk(
                body=(
                    width.to_bytes(4, "big")
                    + height.to_bytes(4, "big")
                    + bytes((bits, 0 if channels == 1 else 2, 0, 0, 0))
                ),
                kind=b"IHDR",
            )
            + OperatorID.__get_png_chunk(body=data, kind=b"IDAT")
            + OperatorID.__get_png_chunk(body=b"", kind=b"IEND")
        )

    @staticmethod
    def __get_png_chunk(*, body: bytes, kind: bytes) -> bytes:
        """Frame a PNG chunk with its length and checksum."""
        return (
            len(body).to_bytes(4, "big")
            + kind
            + body
            + zlib.crc32(kind + body).to_bytes(4, "big")
        )

    @staticmethod
    def __get_sample_layout(*, image: stream) -> tuple[int, int, int, int]:
        """Get dimensions, bits per sample and samples per pixel."""
        width, height = image.get("Width"), image.get("Height")
        bits = image.get("BitsPerComponent", 1 if image.get("ImageMask") else None)
        # Image dimensions must be integer pixel counts.
        if type(width) is not int or type(height) is not int:
            raise ValueError("Invalid inline image dimensions or bits per component.")

        # Both dimensions must be positive.
        if min(width, height) <= 0:
            raise ValueError("Invalid inline image dimensions or bits per component.")

        # The sample depth must be an integer.
        if type(bits) is not int:
            raise ValueError("Invalid inline image dimensions or bits per component.")

        # Reject unsupported sample depths before computing row lengths.
        if bits not in (1, 2, 4, 8, 16):
            raise ValueError("Invalid inline image dimensions or bits per component.")
        space = image.get("ColorSpace")
        # A stencil has one coverage sample per pixel.
        if image.get("ImageMask"):
            return width, height, bits, 1

        # An Indexed image has one palette index per pixel.
        if isinstance(space, list) and space and (space[0] == "Indexed"):
            return width, height, bits, 1
        if isinstance(space, str):
            channels = {"DeviceGray": 1, "DeviceRGB": 3, "DeviceCMYK": 4}.get(space)
            if channels is not None:
                return width, height, bits, channels
        if isinstance(space, list) and len(space) == 2 and space[0] == "ICCBased":
            from borb.pdf.visitor.read.image_decoder.image_color_space import (
                ImageColorSpace,
            )

            channels = ImageColorSpace.get_color_channels(space)
            if channels is not None:
                return width, height, bits, channels
        raise ValueError("Unsupported inline image color space.")

    @staticmethod
    def __get_tiff_header(
        *,
        bits: int,
        channels: int,
        compressed: bool,
        height: int,
        length: int,
        predictor: int,
        width: int,
    ) -> bytes:
        """Build a little-endian single-strip TIFF header for raw or Flate samples."""
        short, long = 3, 4
        tags = [
            (256, long, 1, width),  # ImageWidth
            (257, long, 1, height),  # ImageLength
            (258, short, channels, bits),  # BitsPerSample
            (259, short, 1, 8 if compressed else 1),  # Compression
            (262, short, 1, {1: 1, 3: 2, 4: 5}[channels]),  # PhotometricInterpretation
            (273, long, 1, 0),  # StripOffsets (filled in below)
            (277, short, 1, channels),  # SamplesPerPixel
            (278, long, 1, height),  # RowsPerStrip
            (279, long, 1, length),  # StripByteCounts
            (284, short, 1, 1),  # PlanarConfiguration: interleaved
        ]
        if predictor == 2:
            tags.append((317, short, 1, 2))  # Horizontal differencing

        values_offset = 8 + 2 + 12 * len(tags) + 4
        bits_per_sample = bits.to_bytes(2, "little") * channels if channels > 1 else b""
        strip_offset = values_offset + len(bits_per_sample)
        entries = []
        for tag, field_type, count, value in tags:
            if tag == 273:
                value = strip_offset
            elif tag == 258 and channels > 1:
                value = values_offset
            entries.append(
                tag.to_bytes(2, "little")
                + field_type.to_bytes(2, "little")
                + count.to_bytes(4, "little")
                + value.to_bytes(4, "little")
            )
        return (
            b"II"
            + (42).to_bytes(2, "little")
            + (8).to_bytes(4, "little")
            + len(tags).to_bytes(2, "little")
            + b"".join(entries)
            + b"\x00" * 4  # No next image directory.
            + bits_per_sample
        )

    #
    # PUBLIC
    #

    def apply(
        self,
        operands: typing.List[PDFType],
        page: Page,
        source: Source,
    ) -> None:
        """Accept the marker; BI delegates binary data handling to this class."""
        pass

    @staticmethod
    def get_data_end(*, data: bytes, image: stream, offset: int) -> int:
        """Locate the end from the sample count or the outer filter's own framing."""
        filters = image.get("Filter", [])
        if isinstance(filters, str):
            filters = [filters]
        # Uncompressed data ends after the final byte-aligned row.
        if not filters:
            width, height, bits, channels = OperatorID.__get_sample_layout(image=image)
            return offset + ((width * bits * channels + 7) // 8) * height

        # A compressed image ends at its outer filter's own end marker.
        # Searching for EI inside arbitrary binary samples is not safe.
        outer = filters[0]
        if outer in ("ASCIIHexDecode", "ASCII85Decode"):
            marker = b">" if outer == "ASCIIHexDecode" else b"~>"
            end = data.find(marker, offset)
            if end == -1:
                raise ValueError("Missing end marker for inline image data.")
            return end + len(marker)
        if outer == "DCTDecode":
            return OperatorID.__get_jpeg_end(data=data, offset=offset)
        if outer == "FlateDecode":
            return OperatorID.__get_flate_end(
                data=data, offset=offset, output_limit=OperatorID.__MAX_INFLATED_BYTES
            )
        raise ValueError(f"Unsupported outer inline image filter: {outer}.")

    @staticmethod
    def get_image_payload(*, image: stream) -> bytes | stream | None:
        """Package a supported inline image for the standard lazy image decoder.

        Only ASCII transport filters are stripped here. JPEG and Flate data are
        passed through unchanged. Retain the image dictionary for raw ICC samples.
        Return None for a framed but unsupported image.
        """
        filters = image.get("Filter", [])
        if isinstance(filters, str):
            filters = [filters]
        payload: bytes = image["Bytes"]

        # Peel off ASCII wrappers, leaving the image compression intact.
        index = 0
        while index < len(filters) and filters[index] in (
            "ASCIIHexDecode",
            "ASCII85Decode",
        ):
            filter_name = filters[index]
            marker = b">" if filter_name == "ASCIIHexDecode" else b"~>"
            if not payload.endswith(marker):
                raise ValueError("Missing end marker for inline image data.")
            payload = OperatorID.__get_ascii_bytes(
                data=payload, filter_name=filter_name
            )
            index += 1
        remaining = filters[index:]
        # Only the supported compression types can be packaged for Pillow.
        if remaining not in ([], ["FlateDecode"], ["DCTDecode"]):
            return None

        space = image.get("ColorSpace")
        # Stencil coverage is not an ordinary color image.
        if image.get("ImageMask"):
            return None

        # Keep the embedded profile for unfiltered ICCBased samples.
        # The shared stream decoder applies the profile when pixels are requested.
        if (
            not filters
            and isinstance(space, list)
            and len(space) == 2
            and space[0] == "ICCBased"
        ):
            return image

        # The standalone wrapper only handles named device color spaces.
        if not isinstance(space, str):
            return None
        channels = {"DeviceGray": 1, "DeviceRGB": 3, "DeviceCMYK": 4}.get(space)
        # This wrapper needs a known number of color channels.
        if channels is None:
            return None

        # Non-default decode mappings require sample conversion.
        if image.get("Decode") not in (None, [0, 1] * channels):
            return None
        # JPEG already has a standalone container; no header is needed.
        if remaining == ["DCTDecode"]:
            return payload

        width, height, bits, _ = OperatorID.__get_sample_layout(image=image)
        # The image dimensions must fit signed 32-bit fields.
        if width >= 2**31 or height >= 2**31:
            return None

        # The payload length must fit the wrapper's signed 32-bit field.
        if len(payload) >= 2**31:
            return None

        # Packed samples are supported only for grayscale images.
        if bits != 8 and (channels != 1 or bits not in (1, 2, 4)):
            return None

        compressed = remaining == ["FlateDecode"]
        if not compressed:
            expected = ((width * bits * channels + 7) // 8) * height
            if len(payload) != expected:
                raise ValueError("Unexpected inline image sample count.")
            if bits == 8 and channels in (1, 3):
                # PGM/PPM carries the dimensions while leaving every sample unchanged.
                magic = "P5" if channels == 1 else "P6"
                return f"{magic}\n{width} {height}\n255\n".encode("ascii") + payload

        predictor = 1
        if compressed:
            params = image.get("DecodeParms") or {}
            if isinstance(params, list):
                if len(params) != len(filters):
                    raise ValueError(
                        "Inline image DecodeParms do not match its filters."
                    )
                params = params[index] or {}
            if not isinstance(params, dict):
                return None
            predictor = params.get("Predictor", 1)
            # A predictor describes the same sample layout as the image.
            # Predictor 1 has no row transformation to configure.
            if predictor != 1:
                if params.get("Columns", 1) != width:
                    return None
                if params.get("Colors", 1) != channels:
                    return None
                if params.get("BitsPerComponent", 8) != bits:
                    return None
            if predictor in (10, 11, 12, 13, 14, 15) and channels in (1, 3):
                return OperatorID.__get_png(
                    bits=bits,
                    channels=channels,
                    data=payload,
                    height=height,
                    width=width,
                )
            # Remaining Flate samples can use the TIFF wrapper: either no
            # predictor or eight-bit horizontal differencing.
            if predictor != 1:
                if predictor != 2:
                    return None
                if bits != 8:
                    return None

        return (
            OperatorID.__get_tiff_header(
                bits=bits,
                channels=channels,
                compressed=compressed,
                height=height,
                length=len(payload),
                predictor=predictor,
                width=width,
            )
            + payload
        )

    def get_name(self) -> str:
        """Return the operator token 'ID'."""
        return "ID"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

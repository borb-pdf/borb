#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode JPEG 2000 with a consistent off-by-one tile-part count."""

from __future__ import annotations

import typing
from borb.pdf.visitor.read.image_decoder.image_color_space import ImageColorSpace

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]
    from borb.pdf.primitives import stream


class RepairedJPXImageDecoder:
    """Decode JPEG 2000 with a consistent off-by-one tile-part count."""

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
    def __get_repaired_jpx_payload(*, payload: bytes) -> bytes | None:
        """Repair an off-by-one JPEG 2000 tile-part count without changing pixels."""
        from struct import unpack_from

        data = bytearray(payload)
        start, end = 0, len(data)

        # Locate a codestream inside the JP2 container, or use a bare
        # codestream. Box lengths include the header and may extend to EOF.
        if data[:2] != b"\xff\x4f":
            # A container must begin with the JP2 signature box.
            if data[:12] != b"\x00\x00\x00\x0cjP  \x0d\x0a\x87\x0a":
                return None
            offset = 0
            while offset + 8 <= len(data):
                length, box = unpack_from(">I4s", data, offset)
                header = 8
                if length == 1:
                    if offset + 16 > len(data):
                        return None
                    length = int.from_bytes(data[offset + 8 : offset + 16], "big")
                    header = 16
                elif length == 0:
                    length = len(data) - offset
                # Every box length includes its complete header.
                if length < header:
                    return None

                # Do not follow a box beyond the supplied payload.
                if offset + length > len(data):
                    return None

                if box == b"jp2c":
                    start, end = offset + header, offset + length
                    break
                offset += length
            else:
                return None

        # The selected box must start with the Start of Codestream marker.
        if data[start : start + 2] != b"\xff\x4f":
            return None

        # Read the main header and Start Of Tile-part (SOT) markers. Psot
        # supplies the complete tile-part length, so entropy-coded bytes
        # are never mistaken for markers.
        offset = start + 2
        parts: dict[int, list[tuple[int, int, int]]] = {}
        while offset + 2 <= end:
            marker = data[offset : offset + 2]
            if marker == b"\xff\xd9":
                # The end-of-codestream marker must be the final marker.
                if offset + 2 != end:
                    return None
                break
            if marker == b"\xff\x90":
                # Read only complete SOT headers.
                if offset + 12 > end:
                    return None
                length, tile, size, number, count = unpack_from(
                    ">HHIBB", data, offset + 2
                )
                # The SOT marker segment has a fixed length.
                if length != 10:
                    return None

                # A tile-part must contain at least its own SOT header.
                if size < 12:
                    return None

                # The recorded tile-part length must stay in the codestream.
                if offset + size > end:
                    return None
                parts.setdefault(tile, []).append((offset, number, count))
                offset += size
                continue
            # Only other tile-parts and the end marker may follow a tile-part.
            if parts:
                return None

            # Main-header marker segments begin with 0xff.
            if marker[0] != 255:
                return None

            # A marker segment includes a two-byte length field.
            if offset + 4 > end:
                return None
            length = int.from_bytes(data[offset + 2 : offset + 4], "big")
            if length < 2:
                return None

            # The segment must fit inside the codestream.
            if offset + 2 + length > end:
                return None
            offset += 2 + length
        else:
            return None

        changed = False
        for tile_parts in parts.values():
            count = len(tile_parts)
            # The tile-parts must be consecutive and start at index zero.
            if [number for _, number, _ in tile_parts] != list(range(count)):
                return None

            # A count matching the observed parts, or zero (unspecified), is valid.
            declared = {number for _, _, number in tile_parts}
            if declared in ({count}, {0}):
                continue
            # Some encoders write the last zero-based index as TNsot
            # instead of the total count. Repair only that exact pattern.
            if not 2 <= count <= 255:
                return None

            # All tile-parts must declare the same off-by-one count.
            if declared != {count - 1}:
                return None
            for offset, _, _ in tile_parts:
                data[offset + 11] = count
            changed = True
        # Do not report a repair if the original counts were already valid.
        if not changed:
            return None
        return bytes(data)

    #
    # PUBLIC
    #

    @staticmethod
    def decode(source: stream) -> typing.Optional[PILImage]:
        """Decode JPEG 2000 with a consistent off-by-one tile-part count."""
        from io import BytesIO
        from PIL import Image  # type: ignore[import-not-found]

        payload = source.get("Bytes")
        # Repair requires the JPEG 2000 XObject dictionary.
        if source.get("Subtype") != "Image":
            return None

        # Do not attempt to repair data in other image formats.
        if source.get("Filter") not in ("JPXDecode", ["JPXDecode"]):
            return None

        # This decoder does not combine explicit masks with the repaired image.
        if source.get("Mask") is not None:
            return None

        # Soft-mask compositing is not supported on this path either.
        if source.get("SMask") is not None:
            return None

        # The repair operates on compressed binary data.
        if not isinstance(payload, (bytes, bytearray)):
            return None

        # Only use a repaired payload if the known count defect was found.
        repaired = RepairedJPXImageDecoder.__get_repaired_jpx_payload(
            payload=bytes(payload)
        )
        if repaired is None:
            return None
        with Image.open(BytesIO(repaired), formats=("JPEG2000",)) as image:
            image.load()
            # The repaired codestream must match the PDF's pixel dimensions.
            if image.size != RepairedJPXImageDecoder.__get_pixel_dimensions(
                source=source
            ):
                return None

            # Use Pillow's native color conversion when there is no supported
            # PDF color space to apply to the decoded components.
            space = source.get("ColorSpace")
            if space is None:
                return image.convert("RGBA")
            if image.mode not in ("L", "RGB", "CMYK"):
                return image.convert("RGBA")

            # The color space must describe the same number of components.
            if ImageColorSpace.get_color_channels(space) != len(image.getbands()):
                return None
            return ImageColorSpace.get_color_image(
                data=image.tobytes(),
                intent=source.get("Intent", "RelativeColorimetric"),
                size=image.size,
                space=space,
            )

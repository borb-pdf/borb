#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decode a Group 4 stencil as a black silhouette with transparent cutouts."""

from __future__ import annotations

import typing
from borb.pdf.primitives import stream

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]


class CCITTGroup4StencilDecoder:
    """Decode a Group 4 stencil as a black silhouette with transparent cutouts."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __get_bitmap(
        *, payload: object, source: stream, stencil: bool = False
    ) -> typing.Any:
        """Decode a Group 4 image or stencil to opaque black and white pixels."""
        from PIL import Image  # type: ignore[import-not-found]
        from struct import pack
        import io

        xobject = source
        # Only image XObjects contain fax-compressed pixel data here.
        if xobject.get("Subtype") != "Image":
            return None

        # Group 4 data must use the CCITTFaxDecode filter.
        if xobject.get("Filter") not in ("CCITTFaxDecode", ["CCITTFaxDecode"]):
            return None

        # Fax samples are one bit per pixel.
        if xobject.get("BitsPerComponent") != 1:
            return None

        # Do not confuse stencil coverage with grayscale pixel values.
        if bool(xobject.get("ImageMask", False)) != stencil:
            return None

        # Explicit masks are handled separately.
        if xobject.get("Mask") is not None:
            return None

        # Soft masks are handled separately.
        if xobject.get("SMask") is not None:
            return None

        space = xobject.get("ColorSpace")
        # A stencil has no color space. A fax bitmap must be grayscale,
        # either DeviceGray or a one-component ICCBased color space.
        if not stencil and space != "DeviceGray":
            if not isinstance(space, list):
                return None
            if len(space) != 2:
                return None
            if space[0] != "ICCBased":
                return None
            if not isinstance(space[1], stream):
                return None
            if space[1].get("N") != 1:
                return None

        params = xobject.get("DecodeParms") or {}
        if isinstance(params, list) and len(params) == 1:
            params = params[0] or {}
        if not isinstance(params, dict):
            return None
        k = params.get("K", 0)
        # The fax coding parameter must be an integer.
        if not isinstance(k, int):
            return None

        # Negative K selects Group 4 two-dimensional coding.
        if k >= 0:
            return None

        width, height = xobject.get("Width"), xobject.get("Height")
        # The TIFF wrapper requires integer pixel dimensions.
        if not isinstance(width, int) or not isinstance(height, int):
            return None
        # The TIFF width and height must fit unsigned 32-bit fields.
        if not 0 < width < 2**32 or not 0 < height < 2**32:
            return None

        # The number of encoded columns must match the image width.
        if params.get("Columns", 1728) != width:
            return None

        # An explicit row count must match the image height.
        if params.get("Rows", 0) not in (0, height):
            return None

        # This wrapper expects Group 4 data without end-of-line codes.
        if params.get("EndOfLine", False):
            return None

        # Damaged-row recovery is not supported by this wrapper.
        if params.get("DamagedRowsBeforeError", 0) != 0:
            return None

        decode = xobject.get("Decode", [0, 1])
        if decode not in ([0, 1], [1, 0]):
            return None

        # PDF BlackIs1 and a reversed Decode array each flip polarity.
        photometric = int(bool(params.get("BlackIs1", False)) ^ (decode == [1, 0]))
        # The TIFF strip must contain binary payload data.
        if not isinstance(payload, (bytes, bytearray)):
            return None

        # The strip byte count must fit a nonzero unsigned 32-bit field.
        if not 0 < len(payload) < 2**32:
            return None

        # TIFF Group 4 does not pad each scanline to a byte boundary.
        # Remove PDF-specific alignment bits before wrapping the payload.
        if params.get("EncodedByteAlign", False):
            payload = CCITTGroup4StencilDecoder.__get_unaligned_ccitt_payload(
                payload=bytes(payload), width=width, height=height
            )

        # Wrap the fax bytes in a single-strip TIFF so Pillow can decode them.
        short, long = 3, 4
        tags = (
            (256, long, width),  # ImageWidth
            (257, long, height),  # ImageLength
            (258, short, 1),  # BitsPerSample
            (259, short, 4),  # Compression: CCITT Group 4
            (262, short, photometric),  # PhotometricInterpretation
            (266, short, 1),  # FillOrder: most significant bit first
            (273, long, 0),  # StripOffsets (filled below)
            (277, short, 1),  # SamplesPerPixel
            (278, long, height),  # RowsPerStrip
            (279, long, len(payload)),  # StripByteCounts
            (293, long, 0),  # T6Options: no extensions
        )
        strip_offset = 8 + 2 + 12 * len(tags) + 4
        header = (
            b"II"
            + pack("<HIH", 42, 8, len(tags))
            + b"".join(
                pack("<HHII", tag, field_type, 1, strip_offset if tag == 273 else value)
                for tag, field_type, value in tags
            )
            + pack("<I", 0)  # No next image directory.
        )
        with Image.open(io.BytesIO(header + payload), formats=("TIFF",)) as image:
            image.load()
            return image.convert("RGBA")

    @staticmethod
    def __get_unaligned_ccitt_payload(
        *, height: int, payload: bytes, width: int
    ) -> bytes:
        """Remove zero padding after each Group 4 scanline.

        Use the ITU-T T.4 run-length codewords and T.6 two-dimensional
        modes to locate scanline boundaries. Preserve the compressed runs
        themselves so the existing TIFF/Pillow path still decodes the image.
        """
        from bisect import bisect_right

        # Terminating codes for runs of 0 through 63 pixels.
        white_terminating = (
            "00110101 000111 0111 1000 1011 1100 1110 1111 "
            "10011 10100 00111 01000 001000 000011 110100 110101 "
            "101010 101011 0100111 0001100 0001000 0010111 0000011 0000100 "
            "0101000 0101011 0010011 0100100 0011000 00000010 00000011 00011010 "
            "00011011 00010010 00010011 00010100 00010101 00010110 00010111 00101000 "
            "00101001 00101010 00101011 00101100 00101101 00000100 00000101 00001010 "
            "00001011 01010010 01010011 01010100 01010101 00100100 00100101 01011000 "
            "01011001 01011010 01011011 01001010 01001011 00110010 00110011 00110100 "
        ).split()
        black_terminating = (
            "0000110111 010 11 10 011 0011 0010 00011 "
            "000101 000100 0000100 0000101 0000111 00000100 00000111 000011000 "
            "0000010111 0000011000 0000001000 00001100111 00001101000 00001101100 00000110111 00000101000 "
            "00000010111 00000011000 000011001010 000011001011 000011001100 000011001101 000001101000 000001101001 "
            "000001101010 000001101011 000011010010 000011010011 000011010100 000011010101 000011010110 000011010111 "
            "000001101100 000001101101 000011011010 000011011011 000001010100 000001010101 000001010110 000001010111 "
            "000001100100 000001100101 000001010010 000001010011 000000100100 000000110111 000000111000 000000100111 "
            "000000101000 000001011000 000001011001 000000101011 000000101100 000001011010 000001100110 000001100111 "
        ).split()

        # Makeup codes for runs of 64, 128, ..., 2560 pixels.
        white_makeup = (
            "11011 10010 010111 0110111 00110110 00110111 01100100 01100101 "
            "01101000 01100111 011001100 011001101 011010010 011010011 011010100 011010101 "
            "011010110 011010111 011011000 011011001 011011010 011011011 010011000 010011001 "
            "010011010 011000 010011011 00000001000 00000001100 00000001101 000000010010 000000010011 "
            "000000010100 000000010101 000000010110 000000010111 000000011100 000000011101 000000011110 000000011111 "
        ).split()
        black_makeup = (
            "0000001111 000011001000 000011001001 000001011011 000000110011 000000110100 000000110101 0000001101100 "
            "0000001101101 0000001001010 0000001001011 0000001001100 0000001001101 0000001110010 0000001110011 0000001110100 "
            "0000001110101 0000001110110 0000001110111 0000001010010 0000001010011 0000001010100 0000001010101 0000001011010 "
            "0000001011011 0000001100100 0000001100101 00000001000 00000001100 00000001101 000000010010 000000010011 "
            "000000010100 000000010101 000000010110 000000010111 000000011100 000000011101 000000011110 000000011111 "
        ).split()

        white_codes = {code: i for i, code in enumerate(white_terminating)}
        white_codes.update({code: 64 * (i + 1) for i, code in enumerate(white_makeup)})
        black_codes = {code: i for i, code in enumerate(black_terminating)}
        black_codes.update({code: 64 * (i + 1) for i, code in enumerate(black_makeup)})

        horizontal, pass_mode = 4, 5
        modes = {
            "1": 0,
            "011": 1,
            "010": -1,
            "000011": 2,
            "000010": -2,
            "0000011": 3,
            "0000010": -3,
            "001": horizontal,
            "0001": pass_mode,
        }

        data = "".join(f"{byte:08b}" for byte in payload)
        offset = 0

        def get_code(table: dict[str, int]) -> int:
            """Consume a codeword and return its value from the table."""
            nonlocal offset
            for length in range(1, 14):
                code = data[offset : offset + length]
                if len(code) < length:
                    break
                if code in table:
                    offset += length
                    return table[code]
            raise ValueError("Invalid CCITT codeword.")

        def get_run(white: bool) -> int:
            """Return the number of pixels represented by a complete run."""
            total = 0
            while True:
                codes = black_codes
                if white:
                    codes = white_codes
                count = get_code(codes)
                total += count
                if total > width:
                    raise ValueError("CCITT run exceeds the scanline width.")
                if count < 64:
                    return total

        # The reference line starts entirely white. Store only its
        # black/white transition positions; do not construct pixel rows.
        previous: list[int] = []
        rows: list[str] = []
        for _ in range(height):
            start = offset
            position = -1
            white = True
            transitions: list[int] = []

            while position < width:
                mode = get_code(modes)
                x = max(0, position)
                index = bisect_right(previous, position)
                if index % 2 != int(not white):
                    index += 1
                # At the end of the reference line, the next transition is
                # implicitly at the right edge of the image.
                b1 = width
                if index < len(previous):
                    b1 = previous[index]
                b2 = width
                if index + 1 < len(previous):
                    b2 = previous[index + 1]

                # Horizontal: read two explicit runs of opposite colors.
                if mode == horizontal:
                    a1 = x + get_run(white)
                    a2 = a1 + get_run(not white)
                    if not x < a2 <= width:
                        raise ValueError("Invalid CCITT horizontal run.")
                    transitions.extend((a1, a2))
                    position = a2

                # Pass: skip a pair of transitions in the reference line.
                elif mode == pass_mode:
                    if not x < b2 <= width:
                        raise ValueError("Invalid CCITT pass mode.")
                    position = b2

                # Vertical: one transition relative to the reference line.
                else:
                    a1 = b1 + mode
                    if not x <= a1 <= width:
                        raise ValueError("Invalid CCITT vertical run.")
                    transitions.append(a1)
                    position = a1
                    white = not white

            rows.append(data[start:offset])
            previous = transitions

            # EncodedByteAlign permits only zero fill bits.
            aligned = (offset + 7) // 8 * 8
            if "1" in data[offset:aligned]:
                raise ValueError("Invalid CCITT byte-alignment padding.")
            offset = aligned

        # All rows are accounted for. Supply the standard end-of-facsimile
        # block and pad only the final byte for TIFF.
        eofb = "000000000001000000000001"
        tail = data[offset:]
        if tail.rstrip("0") not in ("", eofb):
            raise ValueError("Unexpected data after CCITT scanlines.")
        encoded = "".join(rows) + eofb
        encoded += "0" * (-len(encoded) % 8)
        return int(encoded, 2).to_bytes(len(encoded) // 8, "big")

    #
    # PUBLIC
    #

    @staticmethod
    def decode(source: stream) -> typing.Optional[PILImage]:
        """Decode a Group 4 stencil as a black silhouette with transparent cutouts.

        The rendering color is not part of ImageEvent; the opaque black pixels
        represent the stencil coverage rather than the original paint color.
        """
        from PIL import Image  # type: ignore[import-not-found]

        # A stencil needs an image XObject dictionary.
        if source.get("Subtype") != "Image":
            return None

        # Ordinary grayscale images are handled by the bitmap decoder.
        if not source.get("ImageMask", False):
            return None
        bitmap = CCITTGroup4StencilDecoder.__get_bitmap(
            payload=source.get("Bytes"), source=source, stencil=True
        )
        if bitmap is None:
            return None
        with bitmap:
            with bitmap.convert("L") as gray:
                with gray.point(list(range(255, -1, -1))) as alpha:
                    image = Image.new("RGBA", bitmap.size, (0, 0, 0, 0))
                    image.putalpha(alpha)
                    return image

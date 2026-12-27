#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Unpack and normalize PDF image samples."""

from __future__ import annotations


import typing

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import stream


class ImageSamples:
    """Unpack and normalize PDF image samples."""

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
    def get_samples(
        *,
        allow_trailing_eol: bool = False,
        bits: int,
        channels: int,
        height: int,
        payload: object,
        source: stream,
        width: int,
    ) -> bytes:
        """Read byte-aligned rows and unpack image samples up to 16 bits."""
        if not isinstance(payload, (bytes, bytearray)):
            raise ValueError("Invalid image payload.")
        filters = source.get("Filter")
        # Normalize Filter to a list, preserving the uncompressed case.
        if not isinstance(filters, list):
            if filters:
                filters = [filters]
            else:
                filters = []

        # The final filter supplies the sample decoding parameters.
        params = source.get("DecodeParms") or {}
        if isinstance(params, list):
            if params:
                params = params[-1] or {}
            else:
                params = {}
        if not isinstance(params, dict):
            raise ValueError("Invalid image decode parameters.")
        if filters and filters[0] == "ASCII85Decode":
            payload = ImageSamples.__read_ascii85_payload(payload=payload)
            filters = filters[1:]
        if filters not in ([], ["FlateDecode"]):
            raise ValueError("Unsupported image sample filter.")
        predictor = params.get("Predictor", 1)
        # A predictor other than 1 transforms rows of a specific layout.
        # Its dimensions must agree with the samples we are about to decode.
        if predictor != 1:
            if params.get("Columns", 1) != width:
                raise ValueError("Image predictor dimensions do not match samples.")
            if params.get("Colors", 1) != channels:
                raise ValueError("Image predictor dimensions do not match samples.")
            if params.get("BitsPerComponent", 8) != bits:
                raise ValueError("Image predictor dimensions do not match samples.")
        stride = (width * channels * bits + 7) // 8
        # Reject predictors that this sample decoder does not implement.
        if predictor not in (1, 2, 10, 11, 12, 13, 14, 15):
            raise ValueError("Unsupported image predictor.")

        # TIFF horizontal differencing here supports only eight-bit samples.
        if predictor == 2 and bits != 8:
            raise ValueError("Unsupported image predictor.")
        expected = (stride + int(predictor >= 10)) * height
        # Some Indexed lookup streams include a final CR or LF. Accept only
        # that exact surplus; never truncate arbitrary oversized pixel data.
        max_bytes = expected + (2 if allow_trailing_eol and predictor == 1 else 0)
        raw = (
            ImageSamples.__inflate_limited(max_bytes=max_bytes, payload=payload)
            if filters
            else bytes(payload)
        )
        if (
            allow_trailing_eol
            and predictor == 1
            and raw[expected:] in (b"\r", b"\n", b"\r\n")
        ):
            raw = raw[:expected]
        if len(raw) != expected:
            raise ValueError("Unexpected image sample count.")

        # TIFF predictor 2 stores differences between neighboring samples.
        if predictor == 2:
            decoded = bytearray(raw)
            for row in range(0, expected, stride):
                for i in range(row + channels, row + stride):
                    decoded[i] = (decoded[i] + decoded[i - channels]) & 255
            raw = bytes(decoded)

        # PNG predictors prepend one filter byte to each scanline.
        if predictor >= 10:
            bpp = max(1, (channels * bits + 7) // 8)
            previous = bytearray(stride)
            decoded = bytearray()
            for offset in range(0, expected, stride + 1):
                filter_type = raw[offset]
                # PNG defines only five row filter types.
                if filter_type > 4:
                    raise ValueError("Unexpected PNG row filter.")

                # A fixed PNG predictor must agree with the row's filter byte.
                if predictor != 15 and filter_type != predictor - 10:
                    raise ValueError("Unexpected PNG row filter.")
                row_data = bytearray(raw[offset + 1 : offset + 1 + stride])
                if filter_type:
                    for i in range(stride):
                        a = row_data[i - bpp] if i >= bpp else 0
                        b = previous[i]
                        c = previous[i - bpp] if i >= bpp else 0
                        if filter_type == 1:
                            factor = a
                        elif filter_type == 2:
                            factor = b
                        elif filter_type == 3:
                            factor = (a + b) // 2
                        else:
                            # Paeth chooses the neighboring sample closest
                            # to a + b - c. Ties prefer left, then above.
                            p = a + b - c
                            pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                            if pa <= pb and pa <= pc:
                                factor = a
                            elif pb <= pc:
                                factor = b
                            else:
                                factor = c
                        row_data[i] = (row_data[i] + factor) & 255
                decoded.extend(row_data)
                previous = row_data
            raw = bytes(decoded)

        # Byte-aligned eight- and sixteen-bit samples are already unpacked.
        if bits in (8, 16):
            return raw

        # The final byte of a row may contain padding bits; never treat them
        # as pixels. Map each input byte to its unpacked samples.
        max_value = (1 << bits) - 1
        table = [
            bytes((b >> shift) & max_value for shift in range(8 - bits, -1, -bits))
            for b in range(256)
        ]
        return b"".join(
            b"".join(table[b] for b in raw[offset : offset + stride])[
                : width * channels
            ]
            for offset in range(0, len(raw), stride)
        )

    @staticmethod
    def get_scaled_samples(
        *, bits: int, channels: int, data: bytes, decode: object
    ) -> bytes:
        """Apply component Decode ranges and normalize samples to eight bits."""
        if decode is None:
            decode = [0, 1] * channels
        # Each component requires a pair of decode endpoints.
        if not isinstance(decode, list) or len(decode) != 2 * channels:
            raise ValueError("Unsupported image Decode range.")

        # This conversion supports only finite numeric values in the unit interval.
        if any((not isinstance(x, (int, float)) or not 0 <= x <= 1 for x in decode)):
            raise ValueError("Unsupported image Decode range.")
        if bits == 8 and decode == [0, 1] * channels:
            return data
        if bits == 16:
            if len(data) % 2:
                raise ValueError("Incomplete 16-bit image sample.")
            # PDF 16-bit components are big-endian. Apply Decode before
            # reducing their precision to the Pillow eight-bit channel.
            result = bytearray()
            for offset in range(0, len(data), 2):
                c = (offset // 2) % channels
                value = int.from_bytes(data[offset : offset + 2], "big") / 65535
                result.append(
                    round(
                        255
                        * (decode[2 * c] + (decode[2 * c + 1] - decode[2 * c]) * value)
                    )
                )
            return bytes(result)
        scale = (1 << bits) - 1
        tables = [
            bytes(
                round(
                    255
                    * (decode[c * 2] + (decode[c * 2 + 1] - decode[c * 2]) * i / scale)
                )
                for i in range(scale + 1)
            )
            for c in range(channels)
        ]
        if channels == 1:
            return data.translate(tables[0] + bytes(256 - len(tables[0])))
        return bytes(tables[i % channels][v] for i, v in enumerate(data))

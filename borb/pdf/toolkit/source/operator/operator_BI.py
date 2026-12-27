#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'BI' PDF operator and its inline image data."""

from __future__ import annotations

import typing

from borb.pdf.primitives import name, stream
from borb.pdf.toolkit.source.operator.operator import Operator
from borb.pdf.toolkit.source.operator.operator_ID import OperatorID
from borb.pdf.visitor.read.facade.content_stream_level_facade_visitor import (
    ContentStreamLevelFacadeVisitor,
)

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import Source


class OperatorBI(Operator):
    """Read an inline image between BI and EI and emit an image event."""

    __WHITE = b"\x00\t\n\x0c\r "
    __BOUNDARY = __WHITE + b"()<>[]{}/%"
    __KEYS = {
        "BPC": "BitsPerComponent",
        "CS": "ColorSpace",
        "D": "Decode",
        "DP": "DecodeParms",
        "F": "Filter",
        "H": "Height",
        "IM": "ImageMask",
        "I": "Interpolate",
        "W": "Width",
    }
    __SPACES = {
        "G": "DeviceGray",
        "RGB": "DeviceRGB",
        "CMYK": "DeviceCMYK",
        "I": "Indexed",
    }
    __FILTERS = {
        "AHx": "ASCIIHexDecode",
        "A85": "ASCII85Decode",
        "LZW": "LZWDecode",
        "Fl": "FlateDecode",
        "RL": "RunLengthDecode",
        "CCF": "CCITTFaxDecode",
        "DCT": "DCTDecode",
    }

    #
    # CONSTRUCTOR
    #

    def __init__(self) -> None:
        """Initialize the inline image reader."""
        super().__init__()
        self.__content_stream_bytes: typing.Optional[bytes] = None
        self.__content_stream_bytes_position: int = 0

    #
    # PRIVATE
    #

    @staticmethod
    def __get_inline_image(
        data: bytes,
        offset: int,
        source: Source,
        visit_operand: typing.Callable[[int], typing.Optional[tuple[PDFType, int]]],
    ) -> tuple[stream, int]:
        """Return a normalized inline image and the next content-stream offset.

        The caller has consumed BI. Use its operand visitor for the dictionary,
        then consume the binary data as a single unit.
        """
        image = stream()
        image.pop("Filter", None)  # A missing Filter means uncompressed samples.
        while True:
            offset = OperatorBI.__skip_whitespace_and_comments(data=data, offset=offset)
            after_id = OperatorBI.__get_token_end(data=data, offset=offset, token=b"ID")
            if after_id is not None:
                break

            try:
                key = visit_operand(offset)
                # The dictionary key must be readable.
                if key is None:
                    raise ValueError("Expected an inline image dictionary key or ID.")

                # Inline image dictionary keys must be PDF names.
                if not isinstance(key[0], name):
                    raise ValueError("Expected an inline image dictionary key or ID.")

                # The parser must advance past the key.
                if key[1] <= offset:
                    raise ValueError("Expected an inline image dictionary key or ID.")
                offset = OperatorBI.__skip_whitespace_and_comments(
                    data=data, offset=key[1]
                )
                value = visit_operand(offset)
                # The dictionary value must be readable.
                if value is None:
                    raise ValueError("Expected an inline image dictionary value.")

                # The parser must advance past the value.
                if value[1] <= offset:
                    raise ValueError("Expected an inline image dictionary value.")
            except (AssertionError, IndexError, UnicodeError) as error:
                raise ValueError("Invalid inline image dictionary.") from error

            key_name: str = str(key[0])
            image[name(OperatorBI.__KEYS.get(key_name, key_name))] = value[0]
            offset = value[1]

        # ID consumes one separator (CRLF is one line ending), not all whitespace.
        # The ID operator must be followed by a delimiter and image data.
        if after_id >= len(data):
            raise ValueError("Expected whitespace after the inline image ID operator.")

        # The delimiter after ID must be whitespace.
        if data[after_id] not in OperatorBI.__WHITE:
            raise ValueError("Expected whitespace after the inline image ID operator.")
        start = after_id + (2 if data[after_id : after_id + 2] == b"\r\n" else 1)

        if "ColorSpace" in image:
            image[name("ColorSpace")] = OperatorBI.__normalize_color_space(
                source=source, space=image["ColorSpace"]
            )
        filters = image.get("Filter")
        if filters is not None:
            entries = filters if isinstance(filters, list) else [filters]
            # An inline Filter array must not be empty.
            if not entries:
                raise ValueError("Expected names in the inline image Filter entry.")

            # Each filter must name a PDF decoding operation.
            if not all((isinstance(item, name) for item in entries)):
                raise ValueError("Expected names in the inline image Filter entry.")
            expanded = [name(OperatorBI.__FILTERS.get(item, item)) for item in entries]
            image[name("Filter")] = (
                expanded if isinstance(filters, list) else expanded[0]
            )

        end = OperatorID.get_data_end(data=data, image=image, offset=start)
        # Whitespace is required before EI, but is not part of the image samples.
        # The content stream must continue past the image bytes.
        if end >= len(data):
            raise ValueError("Expected whitespace and EI after inline image data.")

        # Whitespace separates the image bytes from the EI operator.
        if data[end] not in OperatorBI.__WHITE:
            raise ValueError("Expected whitespace and EI after inline image data.")
        after_ei = OperatorBI.__get_token_end(
            data=data,
            offset=OperatorBI.__skip_whitespace_and_comments(data=data, offset=end),
            token=b"EI",
        )
        if after_ei is None:
            raise ValueError("Expected EI after inline image data.")

        image[name("Subtype")] = name("Image")
        image[name("Bytes")] = data[start:end]
        image[name("Length")] = end - start
        return image, OperatorBI.__skip_whitespace_and_comments(
            data=data, offset=after_ei
        )

    @staticmethod
    def __get_token_end(data: bytes, offset: int, token: bytes) -> int | None:
        """Return the end of a complete keyword, rather than a prefix match."""
        end = offset + len(token)
        # The bytes must match the complete requested token.
        if data[offset:end] != token:
            return None

        # A token at the end of the stream needs no following delimiter.
        if end == len(data):
            return end

        # Otherwise a delimiter must separate it from the next token.
        if data[end] in OperatorBI.__BOUNDARY:
            return end
        return None

    @staticmethod
    def __normalize_color_space(source: Source, space: PDFType) -> PDFType:
        """Expand color space aliases and resolve a named resource color space."""
        if isinstance(space, name):
            space = name(OperatorBI.__SPACES.get(space, space))
            if space not in OperatorBI.__SPACES.values():
                resource = source.get_resource(
                    resource_name=space, resource_type="ColorSpace"
                )
                if resource is not None:
                    space = resource
        # Only Indexed arrays need their base color space expanded here.
        if not isinstance(space, list):
            return space
        if len(space) != 4:
            return space
        if space[0] in ("I", "Indexed"):
            base = space[1]
            if isinstance(base, name):
                base = name(OperatorBI.__SPACES.get(base, base))
                if base not in OperatorBI.__SPACES.values():
                    resource = source.get_resource(
                        resource_name=base, resource_type="ColorSpace"
                    )
                    if resource is not None:
                        base = resource
            return [name("Indexed"), base, *space[2:]]
        return space

    @staticmethod
    def __skip_whitespace_and_comments(data: bytes, offset: int) -> int:
        """Skip PDF whitespace and comments outside the image payload."""
        while offset < len(data):
            if data[offset] in OperatorBI.__WHITE:
                offset += 1
            elif data[offset] == 0x25:
                while offset < len(data) and data[offset] not in b"\r\n":
                    offset += 1
            else:
                break
        return offset

    #
    # PUBLIC
    #

    def apply(
        self,
        operands: typing.List[PDFType],
        page: Page,
        source: Source,
    ) -> None:
        """Consume the inline image and emit an image event."""
        data = self.__content_stream_bytes
        if data is None:
            raise ValueError("BI requires the decoded content stream bytes.")
        self.__content_stream_bytes = None

        # BI is followed by a dictionary, ID, binary samples and EI. Read the
        # dictionary using the same operand visitor as the source.
        visitor = ContentStreamLevelFacadeVisitor()
        visitor.visit(data)
        image, position = self.__get_inline_image(
            data=data,
            offset=self.__content_stream_bytes_position,
            source=source,
            visit_operand=visitor.visit,
        )
        self.__content_stream_bytes_position = position

        # Package the samples. Leave pixel and color decoding to ImageEvent.
        payload = OperatorID.get_image_payload(image=image)

        # Unsupported image types have already been consumed in full.
        # Resume at the next operator without emitting an image event.
        if payload is None:
            return

        # Use the same position and display size as Do, without adding an
        # artificial XObject to the page resources.
        x, y, width, height = source.get_image_bounds()
        source.image(
            x=x,
            y=y,
            width=width,
            height=height,
            image=payload,  # type: ignore[arg-type]
            xobject_resource=name(""),
        )

    def get_content_stream_bytes_position(self) -> int:
        """Return the offset at which parsing should resume after the image."""
        return self.__content_stream_bytes_position

    def get_name(self) -> str:
        """Return the operator token 'BI'."""
        return "BI"

    def get_number_of_operands(self) -> int:
        """Return 0; BI consumes the following image data separately."""
        return 0

    def set_content_stream_bytes(
        self, content_stream_bytes: bytes, position: int
    ) -> None:
        """Set the decoded content and the offset immediately after BI."""
        self.__content_stream_bytes = content_stream_bytes
        self.__content_stream_bytes_position = position

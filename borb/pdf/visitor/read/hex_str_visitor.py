#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read hexadecimal string tokens without decoding their payloads."""

from __future__ import annotations

import typing

from borb.pdf.primitives import hexstr
from borb.pdf.visitor.read.read_visitor import ReadVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class HexStrVisitor(ReadVisitor):
    """Read hexadecimal string tokens without decoding their payloads."""

    __STR_CLOSE_BRACKET = b">"
    __STR_OPEN_BRACKET = b"<"

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #
    def visit(
        self, node: typing.Union[int, PDFType]
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Read the digit text inside a PDF hexadecimal string.

        Return the hex digits as a Python string, not the decoded payload bytes.
        Ignore PDF whitespace and preserve the hexadecimal string type.

        Return the parsed value and next byte offset, or None if not recognized.
        """
        if not isinstance(node, int):
            return None
        if self.get_bytes()[node : node + 1] != HexStrVisitor.__STR_OPEN_BRACKET:
            return None

        end = self.get_bytes().find(HexStrVisitor.__STR_CLOSE_BRACKET, node)
        if end == -1:
            return None
        digits = self.get_bytes()[node + 1 : end].translate(None, b"\x00\t\n\f\r ")
        if any(digit not in b"0123456789abcdefABCDEF" for digit in digits):
            return None
        value = hexstr(digits.decode("ascii"))

        from borb.pdf.visitor.read.facade.document_level_facade_visitor import (
            DocumentLevelFacadeVisitor,
        )

        facade = self.get_parent()
        if (
            isinstance(facade, DocumentLevelFacadeVisitor)
            and facade.is_decrypting_object()
        ):
            plaintext = facade.decrypt_string(value.to_bytes())
            if plaintext is not None:
                value = hexstr(plaintext.hex().upper())
        return value, end + 1

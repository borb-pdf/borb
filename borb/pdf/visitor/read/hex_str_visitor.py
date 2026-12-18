#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read hexadecimal string tokens without decoding their payloads."""

import typing

from borb.pdf.primitives import PDFType, hexstr
from borb.pdf.visitor.read.read_visitor import ReadVisitor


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
        Whitespace inside the delimiters is not accepted.

        Return the parsed value and next byte offset, or None if not recognized.
        """
        if not isinstance(node, int):
            return None
        if self.get_bytes()[node : node + 1] != HexStrVisitor.__STR_OPEN_BRACKET:
            return None

        i: int = node
        j: int = self.get_bytes().find(HexStrVisitor.__STR_CLOSE_BRACKET, node)
        if any(
            [x not in b"0123456789abcdefABCDEF" for x in self.get_bytes()[i + 1 : j]]
        ):
            return None

        # return
        return hexstr(self.get_bytes()[i + 1 : j].decode("ascii")), j + 1

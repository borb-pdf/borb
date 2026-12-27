#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read PDF real numbers."""

from __future__ import annotations

import typing

from borb.pdf.visitor.read.read_visitor import ReadVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class FloatVisitor(ReadVisitor):
    """Read PDF real numbers."""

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
        """Read a PDF real number from a byte offset.

        Return the parsed value and next byte offset, or None if not recognized.
        """
        if not isinstance(node, int):
            return None
        if self.get_bytes()[node] not in b"-.0123456789":
            return None

        i: int = node
        j: int = node
        if self.get_bytes()[j : j + 1] == b"-":
            j += 1

        # process any number of leading digits
        has_seen_leading_digits: bool = False
        while self.get_bytes()[j] in b"0123456789":
            has_seen_leading_digits = True
            j += 1

        # process period
        has_seen_period: bool = False
        if self.get_bytes()[j : j + 1] == b".":
            has_seen_period = True
            j += 1

        # process any number of trailing digits
        has_seen_trailing_digits: bool = False
        while self.get_bytes()[j] in b"0123456789":
            has_seen_trailing_digits = True
            j += 1

        if not has_seen_period:
            return None
        if not (has_seen_leading_digits or has_seen_trailing_digits):
            return None

        return float(self.get_bytes()[i:j]), j

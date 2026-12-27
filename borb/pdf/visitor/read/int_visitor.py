#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read PDF integers."""

from __future__ import annotations

import typing

from borb.pdf.visitor.read.read_visitor import ReadVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class IntVisitor(ReadVisitor):
    """Read PDF integers."""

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
        """Read a PDF integer from a byte offset.

        Return the parsed value and next byte offset, or None if not recognized.
        """
        if not isinstance(node, int):
            return None
        if self.get_bytes()[node] not in b"-0123456789":
            return None

        i: int = node
        j: int = node
        if self.get_bytes()[j : j + 1] == b"-":
            j += 1
        while self.get_bytes()[j] in b"0123456789":
            j += 1

        return int(self.get_bytes()[i:j]), j

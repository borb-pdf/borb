#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read the PDF Boolean keywords true and false."""

from __future__ import annotations

import typing

from borb.pdf.visitor.read.read_visitor import ReadVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class BoolVisitor(ReadVisitor):
    """Read the PDF Boolean keywords true and false."""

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
        """Read the PDF keyword true or false at a byte offset.

        Return the parsed value and next byte offset, or None if not recognized.
        """
        if not isinstance(node, int):
            return None
        if self.get_bytes()[node : node + 4] == b"true":
            return True, node + 4
        if self.get_bytes()[node : node + 5] == b"false":
            return False, node + 5
        return None

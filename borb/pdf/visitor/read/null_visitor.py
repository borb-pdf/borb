#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read the PDF null keyword."""

from __future__ import annotations

import typing

from borb.pdf.visitor.read.read_visitor import ReadVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class NullVisitor(ReadVisitor):
    """Read the PDF null keyword."""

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
        """Read the PDF keyword null at a byte offset.

        A recognized null produces a tuple whose first element is None; an
        unrecognized token produces None instead.

        Return the parsed value and next byte offset, or None if not recognized.
        """
        if not isinstance(node, int):
            return None
        if self.get_bytes()[node : node + 4] != b"null":
            return None

        # return
        return (None, node + 4)  # type: ignore[return-value]

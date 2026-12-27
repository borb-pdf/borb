#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read slash-prefixed PDF names."""

from __future__ import annotations

import typing

from borb.pdf.primitives import name
from borb.pdf.visitor.read.read_visitor import ReadVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class NameVisitor(ReadVisitor):
    """Read slash-prefixed PDF names."""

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
        """Read a slash-prefixed PDF name from a byte offset.

        Return the parsed value and next byte offset, or None if not recognized.
        """
        if not isinstance(node, int):
            return None
        if self.get_bytes()[node : node + 1] != b"/":
            return None

        # find
        i: int = node
        j: int = node + 1
        while self.get_bytes()[j] not in b"()<>[]{}/%\x00\x09\x0a\x0c\x0d\x20":
            j += 1

        # return
        return name(self.get_bytes()[i + 1 : j].decode()), j

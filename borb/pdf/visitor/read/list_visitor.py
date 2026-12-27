#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read PDF arrays."""

from __future__ import annotations

import typing

from borb.pdf.visitor.read.read_visitor import ReadVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class ListVisitor(ReadVisitor):
    """Read PDF arrays."""

    __LIST_CLOSE_BRACKETS = b"]"
    __LIST_OPEN_BRACKETS = b"["
    __SPACE = b" "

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
        """Read a PDF array from a byte offset.

        Return the parsed value and next byte offset, or None if not recognized.
        """
        if not isinstance(node, int):
            return None
        if self.get_bytes()[node : node + 1] != ListVisitor.__LIST_OPEN_BRACKETS:
            return None

        retval: typing.List[PDFType] = []
        i: int = node + 1
        while i < len(self.get_bytes()):

            # keep track of depth of list
            if self.get_bytes()[i : i + 1] == ListVisitor.__LIST_CLOSE_BRACKETS:
                i += 1
                break

            # read a space
            if self.get_bytes()[i : i + 1] == ListVisitor.__SPACE:
                i += 1
                continue

            # IF we see a newline (\n\r)
            # THEN skip
            if self.get_bytes()[i : i + 2] == b"\n\r":
                i += 2
                continue
            if self.get_bytes()[i : i + 2] == b"\r\n":
                i += 2
                continue
            if self.get_bytes()[i : i + 1] == b"\n":
                i += 1
                continue
            if self.get_bytes()[i : i + 1] == b"\r":
                i += 1
                continue

            val_and_i = self.go_to_root_visitor_and_visit(i)
            assert val_and_i is not None
            val, i = val_and_i
            retval += [val]

        # return
        return retval, i

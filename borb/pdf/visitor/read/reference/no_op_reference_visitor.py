#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Parse indirect references without resolving their targets."""

from __future__ import annotations

import typing

from borb.pdf.primitives import reference
from borb.pdf.visitor.read.reference.generic_reference_visitor import (
    GenericReferenceVisitor,
)

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType
    from borb.pdf.visitor.read.read_visitor import ReadVisitor


class NoOpReferenceVisitor(GenericReferenceVisitor):
    """Parse indirect references without resolving their targets."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, root: typing.Optional[ReadVisitor] = None) -> None:
        """Initialize the reference visitor with an optional parent.

        :param root: The immediate parent visitor, if any.
        """
        super().__init__(root=root)

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def visit(
        self, node: typing.Union[int, PDFType]
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Read an indirect reference without resolving its target.

        Return the reference and the next offset, or None if no reference is read.
        """
        if not isinstance(node, int):
            return None
        if self.get_bytes()[node] not in b"0123456789":
            return None

        # read object nr
        i: int = node
        j: int = node
        while self.get_bytes()[j] in b"0123456789":
            j += 1
        object_nr: int = int(self.get_bytes()[i:j].decode())

        # read space
        i = j
        if self.get_bytes()[i : i + 1] != b" ":
            return None
        while self.get_bytes()[j : j + 1] == b" ":
            j += 1

        # read generation number
        i = j
        if self.get_bytes()[i] not in b"0123456789":
            return None
        while self.get_bytes()[j] in b"0123456789":
            j += 1
        generation_nr: int = int(self.get_bytes()[i:j].decode())

        # read space
        i = j
        if self.get_bytes()[i : i + 1] != b" ":
            return None
        while self.get_bytes()[j : j + 1] == b" ":
            j += 1

        # read 'R'
        i = j
        if self.get_bytes()[i : i + 1] != b"R":
            return None
        i += 1

        # return
        return reference(object_nr=object_nr, generation_nr=generation_nr), i

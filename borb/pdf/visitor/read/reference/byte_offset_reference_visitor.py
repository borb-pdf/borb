#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Resolve indirect references to file offsets."""

from __future__ import annotations

import logging
import typing

from borb.pdf.visitor.read.reference.generic_reference_visitor import (
    GenericReferenceVisitor,
)

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType, reference
    from borb.pdf.visitor.read.read_visitor import ReadVisitor


class ByteOffsetReferenceVisitor(GenericReferenceVisitor):
    """Resolve indirect references to file offsets."""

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

    def _visit_from_object(
        self, node: reference
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Resolve a reference that points to an indirect object at a file offset."""
        # IF there is no byte offset
        # THEN return
        node_byte_offset: typing.Optional[int] = node.get_byte_offset()
        if node_byte_offset is None:
            return None

        # IF we are already resolving the reference
        # THEN do nothing and return
        if self._is_being_resolved(node):
            return node, -1

        # mark the reference as being resolved
        self._mark_as_being_resolved(node)

        # visit the byte offset
        referenced_object_and_blank = self.go_to_root_visitor_and_visit(
            node_byte_offset
        )
        if referenced_object_and_blank is None:
            # fmt: off
            logger = logging.getLogger(__name__)
            logger.debug(f"Unable to resolve {node} R (redirects to byte {node.get_byte_offset()}), read returns None")
            return node, -1
            # fmt: on

        # set the referenced_object in the reference
        node._reference__referenced_object = referenced_object_and_blank[0]  # type: ignore[attr-defined]

        # return
        return referenced_object_and_blank[0], -1

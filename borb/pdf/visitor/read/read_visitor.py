#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Provide shared context and dispatch for PDF read visitors."""

from __future__ import annotations

import typing

from borb.pdf.visitor.node_visitor import NodeVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class ReadVisitor(NodeVisitor):
    """Share a parent link and parsing context between read visitors."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, root: typing.Optional[ReadVisitor] = None) -> None:
        """Initialize the visitor with an optional parent.

        :param root: The immediate parent visitor, if any.
        """
        super().__init__()
        self.__parent: typing.Optional[ReadVisitor] = root

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_bytes(self) -> bytes:
        """Return the bytes from the nearest enclosing read facade."""
        # go to FIRST root visitor
        # this is to ensure that when we are working with an object stream
        # we process the bytes from the stream, rather than the bytes from the
        # underlying PDF document
        from borb.pdf.visitor.read.facade.facade_visitor import FacadeVisitor

        root_visitor: ReadVisitor = self
        while root_visitor._ReadVisitor__parent is not None:  # type: ignore[attr-defined]
            root_visitor = root_visitor._ReadVisitor__parent  # type: ignore[attr-defined]
            if isinstance(root_visitor, FacadeVisitor):
                break

        # return its source
        assert isinstance(root_visitor, FacadeVisitor)
        return root_visitor.get_bytes()

    def get_parent(self) -> typing.Optional[NodeVisitor]:
        """Return this visitor's immediate parent, or None if it has no parent."""
        return self.__parent

    def get_root(self) -> NodeVisitor:
        """Return the topmost visitor in the parent chain.

        Return this visitor itself if it has no parent.
        """
        p: ReadVisitor = self
        while p.__parent is not None:
            p = p.__parent
        return p

    def go_to_root_visitor_and_visit(
        self, node: typing.Union[bytes, int]
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Forward the input to visit() on the topmost visitor and return its result."""
        r: typing.Optional[NodeVisitor] = self.get_root()
        if r is None:
            return None
        return r.visit(node=node)

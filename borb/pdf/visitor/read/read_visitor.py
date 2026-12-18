#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Visitor class for reading and processing PDF nodes.

`ReadVisitor` is a subclass of `NodeVisitor` that provides functionality
for visiting and processing PDF nodes. It works within the visitor pattern
and is designed to interact with the root visitor (`FacadeVisitor`) to
traverse and process different parts of a PDF document.

This class serves as a generic visitor that can be used to handle reading
operations on PDF nodes, delegating the actual logic to the root visitor
and simplifying the management of PDF traversal.
"""

import typing

from borb.pdf.primitives import PDFType
from borb.pdf.visitor.node_visitor import NodeVisitor


class ReadVisitor(NodeVisitor):
    """
    Visitor class for reading and processing PDF nodes.

    `ReadVisitor` is a subclass of `NodeVisitor` that provides functionality
    for visiting and processing PDF nodes. It works within the visitor pattern
    and is designed to interact with the root visitor (`FacadeVisitor`) to
    traverse and process different parts of a PDF document.

    This class serves as a generic visitor that can be used to handle reading
    operations on PDF nodes, delegating the actual logic to the root visitor
    and simplifying the management of PDF traversal.
    """

    #
    # CONSTRUCTOR
    #

    def __init__(self, root: typing.Optional["ReadVisitor"] = None) -> None:
        """
        Initialize a ReadVisitor instance.

        This constructor initializes the `ReadVisitor` class, which is a visitor
        for processing PDF nodes. The visitor may optionally be given a reference
        to a root visitor (`FacadeVisitor`) to delegate the processing of PDF nodes.
        The root visitor serves as the main controller for node traversal, and this
        class allows for interaction with that root instance.

        :param root: An optional reference to the root visitor (`FacadeVisitor`)
                     which will be used to delegate the visiting of PDF nodes.
        """
        super().__init__()
        self.__parent: typing.Optional["ReadVisitor"] = root

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_bytes(self) -> bytes:
        """
        Retrieve the raw PDF byte data being processed.

        This method returns the PDF byte data that the root visitor (`DocumentLevelFacadeVisitor`)
        is currently processing. The byte data is stored and managed by the root visitor
        and can be accessed through this method. It allows subclasses of `ReadVisitor`
        to access the PDF content for further processing or analysis.

        :return: The raw PDF byte data as a `bytes` object.
        """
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
        """
        Delegate the visiting of a PDF node to the root visitor.

        This method checks if a root visitor instance is set and whether it is of
        the type `DocumentLevelFacadeVisitor`. If so, it invokes the `generic_visit` method of
        the root visitor, passing the specified node for processing. This allows
        for a centralized approach to handling PDF node traversal through the
        root visitor.

        :param node:    The PDF node to be visited, represented as a `PDFType`.
        :return:        True if the node was processed by the root visitor, False otherwise.
        """
        r: typing.Optional[NodeVisitor] = self.get_root()
        if r is None:
            return None
        return r.visit(node=node)

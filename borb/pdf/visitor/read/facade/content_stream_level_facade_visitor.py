#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""Read PDF operands from a decoded content stream."""

import typing

from borb.pdf.primitives import PDFType
from borb.pdf.visitor.read.facade.facade_visitor import FacadeVisitor
from borb.pdf.visitor.read.read_visitor import ReadVisitor


class ContentStreamLevelFacadeVisitor(FacadeVisitor):
    """Provide an independent read root for content-stream operands."""

    #
    # CONSTRUCTOR
    #

    def __init__(self) -> None:
        """Bind decoded content and set up the operand visitors."""
        super().__init__(root=None)

        from borb.pdf.visitor.read.bool_visitor import BoolVisitor
        from borb.pdf.visitor.read.dict_visitor import DictVisitor
        from borb.pdf.visitor.read.float_visitor import FloatVisitor
        from borb.pdf.visitor.read.hex_str_visitor import HexStrVisitor
        from borb.pdf.visitor.read.int_visitor import IntVisitor
        from borb.pdf.visitor.read.list_visitor import ListVisitor
        from borb.pdf.visitor.read.name_visitor import NameVisitor
        from borb.pdf.visitor.read.null_visitor import NullVisitor
        from borb.pdf.visitor.read.str_visitor import StrVisitor

        self.__source = b""
        self.__visitors: typing.List[ReadVisitor] = [
            DictVisitor(root=self),
            ListVisitor(root=self),
            StrVisitor(root=self),
            HexStrVisitor(root=self),
            NullVisitor(root=self),
            NameVisitor(root=self),
            BoolVisitor(root=self),
            FloatVisitor(root=self),
            IntVisitor(root=self),
        ]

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
        return self.__source

    def visit(
        self, node: typing.Union[bytes, int]
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Return the operand and next absolute offset, or None.

        Passing bytes binds a new stream and starts at offset zero.
        Passing an integer reads at that offset in the current stream.
        """
        if isinstance(node, bytes):
            self.__source = node
            node = 0

        if not 0 <= node < len(self.__source):
            return None

        for visitor in self.__visitors:
            result = visitor.visit(node=node)
            if result is not None:
                return result
        return None

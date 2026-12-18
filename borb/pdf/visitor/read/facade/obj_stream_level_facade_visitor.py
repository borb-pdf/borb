#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Parse PDF objects from decoded object streams.

Indirect references are left unresolved so the enclosing document visitor
can resolve them against the document's cross-reference table.
"""

from borb.pdf.visitor.read.facade.document_level_facade_visitor import (
    DocumentLevelFacadeVisitor,
)


class ObjectStreamLevelFacadeVisitor(DocumentLevelFacadeVisitor):
    """Parse PDF objects from decoded object streams.

    Indirect references are left unresolved so the enclosing document visitor
    can resolve them against the document's cross-reference table.
    """

    #
    # CONSTRUCTOR
    #
    def __init__(self):
        """Register the visitors needed to parse decoded object streams.

        Use a no-op reference visitor so indirect references are parsed without
        being resolved against the document's cross-reference table.
        """
        super().__init__()
        from borb.pdf.visitor.read.dict_visitor import DictVisitor
        from borb.pdf.visitor.read.list_visitor import ListVisitor
        from borb.pdf.visitor.read.str_visitor import StrVisitor
        from borb.pdf.visitor.read.hex_str_visitor import HexStrVisitor
        from borb.pdf.visitor.read.obj_visitor import ObjVisitor
        from borb.pdf.visitor.read.name_visitor import NameVisitor
        from borb.pdf.visitor.read.float_visitor import FloatVisitor
        from borb.pdf.visitor.read.int_visitor import IntVisitor
        from borb.pdf.visitor.read.bool_visitor import BoolVisitor
        from borb.pdf.visitor.read.null_visitor import NullVisitor
        from borb.pdf.visitor.read.date_str_visitor import DateStrVisitor
        from borb.pdf.visitor.read.reference_visitor.no_op_reference_visitor import (
            NoOpReferenceVisitor,
        )

        self._DocumentLevelFacadeVisitor__visitors = [
            ObjVisitor(root=self),
            # aggregation types
            DictVisitor(root=self),
            ListVisitor(root=self),
            # reference type
            NoOpReferenceVisitor(root=self),
            # primitive types
            DateStrVisitor(root=self),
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

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Dispatch PDF writes and own the output buffer."""

from __future__ import annotations

import typing

from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType, reference
    from borb.pdf.visitor.node_visitor import NodeVisitor


class DocumentLevelFacadeVisitor(WriteNewVisitor):
    """Dispatch PDF writes and own the output buffer."""

    __SPACE = b" "[0]
    __NEWLINE = b"\n"[0]

    #
    # CONSTRUCTOR
    #

    def __init__(self, subset_fonts: bool = False):
        """
        Initialize the DocumentLevelFacadeVisitor object to manage and coordinate multiple WriteNewVisitor instances.

        The constructor sets up the `DocumentLevelFacadeVisitor` by preparing it to manage different
        `WriteNewVisitor` objects, each responsible for handling specific tasks like
        writing PDF pages, text, annotations, or other document elements. This
        initialization process enables the `DocumentLevelFacadeVisitor` to serve as the central
        controller for document writing and persistence, ensuring that all sections
        of the PDF are handled by the appropriate visitor.
        """
        super().__init__()
        from borb.pdf.document import Document

        self.__document: typing.Optional[Document] = None
        # imports
        # fmt: off
        from borb.pdf.visitor.validate.validation_visitor import ValidationVisitor
        from borb.pdf.visitor.write_new.bool_visitor import BoolVisitor
        from borb.pdf.visitor.write_new.build_xref_visitor import BuildXRefVisitor
        from borb.pdf.visitor.write_new.default_stream_compression_visitor import DefaultStreamCompressionVisitor
        from borb.pdf.visitor.write_new.dict_visitor import DictVisitor
        from borb.pdf.visitor.write_new.document_visitor import DocumentVisitor
        from borb.pdf.visitor.write_new.float_visitor import FloatVisitor
        from borb.pdf.visitor.write_new.hex_str_visitor import HexStrVisitor
        from borb.pdf.visitor.write_new.inject_markinfo_visitor import InjectMarkInfoVisitor
        from borb.pdf.visitor.write_new.inject_srgb_outputintent_visitor import InjectsRGBOutputIntentVisitor
        from borb.pdf.visitor.write_new.inject_struct_tree_root_visitor import InjectStructTreeRootVisitor
        from borb.pdf.visitor.write_new.inject_version_as_comment_visitor import InjectVersionAsCommentVisitor
        from borb.pdf.visitor.write_new.inject_xmp_metadata_visitor import InjectXMPMetadataVisitor
        from borb.pdf.visitor.write_new.int_visitor import IntVisitor
        from borb.pdf.visitor.write_new.list_visitor import ListVisitor
        from borb.pdf.visitor.write_new.referenced_object_visitor import ReferencedObjectVisitor
        from borb.pdf.visitor.write_new.reference_visitor import ReferenceVisitor
        from borb.pdf.visitor.write_new.replace_str_by_name_visitor import ReplaceStrByNameVisitor
        from borb.pdf.visitor.write_new.stream_visitor import StreamVisitor
        from borb.pdf.visitor.write_new.str_visitor import StrVisitor
        from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor
        from borb.pdf.visitor.write_new.subset_fonts_visitor import SubsetFontsVisitor
        # fmt: on

        # build the visitor list
        self.__visitors: typing.List[NodeVisitor] = [  # type: ignore[annotation-unchecked]
            # PDF/A
            InjectMarkInfoVisitor(root=self),
            InjectsRGBOutputIntentVisitor(root=self),
            InjectStructTreeRootVisitor(root=self),
            InjectXMPMetadataVisitor(root=self),
            # XREF
            BuildXRefVisitor(root=self),
            # Usability
            ReplaceStrByNameVisitor(root=self),
            DefaultStreamCompressionVisitor(root=self),
            # Conformance
            ValidationVisitor(root=self),
            # Types (prio)
            DocumentVisitor(root=self),
            InjectVersionAsCommentVisitor(root=self),
            ReferencedObjectVisitor(root=self),
            # Types
            BoolVisitor(root=self),
            DictVisitor(root=self),
            FloatVisitor(root=self),
            HexStrVisitor(root=self),
            IntVisitor(root=self),
            ListVisitor(root=self),
            ReferenceVisitor(root=self),
            StreamVisitor(root=self),
            StrVisitor(root=self),
        ]
        if subset_fonts:
            self.__visitors.insert(0, SubsetFontsVisitor(root=self))

        self.__destination: bytes = b""  # type: ignore[annotation-unchecked]

    #
    # PRIVATE
    #

    def _append_bytes(self, b: bytes) -> DocumentLevelFacadeVisitor:
        """Append bytes to the serialized document output."""
        self.__destination += b
        return self

    #
    # PUBLIC
    #

    def bytes(self) -> bytes:
        """Return the buffered PDF output bytes."""
        return self.__destination

    def get_reference(self, node: PDFType) -> PDFType:
        """Return the first cross-reference entry pointing to this exact node.

        If there is no matching entry or active document, return the node.
        """
        if self.__document is None:
            return node
        xref = self.__document.get("XRef", [])
        matching_reference: typing.Optional[reference] = next(
            iter([x for x in xref if id(x.get_referenced_object()) == id(node)]), None
        )
        if matching_reference is None:
            return node
        return matching_reference

    def tell(self) -> int:
        """Return the current output offset in bytes."""
        return len(self.__destination)

    def visit(self, node: typing.Any) -> bool:
        """Dispatch the node to the first write visitor that handles it.

        Return True if the visitor handled the node; otherwise, return False.
        """
        from borb.pdf.document import Document

        if isinstance(node, Document):
            self.__document = node
        for v in self.__visitors:
            if v is self:
                continue
            if v.visit(node):
                return True
        # default case
        return False

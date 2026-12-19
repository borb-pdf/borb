#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Dispatch reads for complete PDF documents."""

import logging
import typing

from borb.pdf.primitives import PDFType, reference
from borb.pdf.visitor.read.read_visitor import ReadVisitor
from borb.pdf.visitor.read.facade.facade_visitor import FacadeVisitor


class DocumentLevelFacadeVisitor(FacadeVisitor):
    """Dispatch PDF reads and own the document's bytes, xref entries, and cache."""

    #
    # CONSTRUCTOR
    #

    def __init__(self):
        """Register the document read visitors and initialize parsing state."""
        super().__init__(root=None)
        from borb.pdf.visitor.read.read_visitor import ReadVisitor
        from borb.pdf.visitor.read.document_visitor import DocumentVisitor
        from borb.pdf.visitor.read.plaintext_xref_visitor import PlaintextXRefVisitor
        from borb.pdf.visitor.read.dict_visitor import DictVisitor
        from borb.pdf.visitor.read.list_visitor import ListVisitor
        from borb.pdf.visitor.read.str_visitor import StrVisitor
        from borb.pdf.visitor.read.hex_str_visitor import HexStrVisitor
        from borb.pdf.visitor.read.obj_visitor import ObjVisitor
        from borb.pdf.visitor.read.name_visitor import NameVisitor
        from borb.pdf.visitor.read.float_visitor import FloatVisitor
        from borb.pdf.visitor.read.int_visitor import IntVisitor
        from borb.pdf.visitor.read.bool_visitor import BoolVisitor
        from borb.pdf.visitor.read.compressed_xref_visitor import CompressedXRefVisitor
        from borb.pdf.visitor.read.null_visitor import NullVisitor
        from borb.pdf.visitor.read.date_str_visitor import DateStrVisitor
        from borb.pdf.visitor.read.reference_visitor.byte_offset_reference_visitor import (
            ByteOffsetReferenceVisitor,
        )
        from borb.pdf.visitor.read.reference_visitor.obj_stm_reference_visitor import (
            ObjStmReferenceVisitor,
        )

        self.__visitors: typing.List[ReadVisitor] = [  # type: ignore[annotation-unchecked]
            DocumentVisitor(root=self),
            PlaintextXRefVisitor(root=self),
            CompressedXRefVisitor(root=self),
            ObjVisitor(root=self),
            # aggregation types
            DictVisitor(root=self),
            ListVisitor(root=self),
            # reference type
            ByteOffsetReferenceVisitor(root=self),
            ObjStmReferenceVisitor(root=self),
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
        self.__source: bytes = b""  # type: ignore[annotation-unchecked]
        self.__references_being_resolved: typing.Set[int] = set()  # type: ignore[annotation-unchecked]
        self.__xref: typing.List[reference] = []  # type: ignore[annotation-unchecked]
        self.__cache: typing.Dict[int, typing.Any] = {}

    #
    # PRIVATE
    #

    @staticmethod
    def __get_stack_size(size=2):
        import sys

        frame = sys._getframe(size)
        count: int = size
        while frame.f_back is not None:
            frame = frame.f_back
            count += 1
        return count

    #
    # PUBLIC
    #

    def append_to_xref(
        self, refs: typing.List[reference]
    ) -> "DocumentLevelFacadeVisitor":
        """Append cross-reference entries in the order supplied and return this visitor."""
        self.__xref.extend(refs)
        return self

    def get_bytes(self) -> bytes:
        """Return the PDF bytes bound to this visitor."""
        return self.__source

    def get_child_by_class(self, cls: typing.Type) -> typing.Optional[ReadVisitor]:
        """Return the first registered child that is an instance of `cls`, or None."""
        for c in self.__visitors:
            if isinstance(c, cls):
                return c
        return None

    def get_document_bound_reference(
        self, ref: reference
    ) -> typing.Optional[reference]:
        """Return the last xref entry matching `r` by object and generation number.

        Return None if no entry matches.
        """
        for xref_table_entry in self.__xref[::-1]:
            if (
                xref_table_entry.get_object_nr() == ref.get_object_nr()
                and xref_table_entry.get_generation_nr() == ref.get_generation_nr()
            ):
                return xref_table_entry
        return None

    def get_reference_is_being_resolved(self, ref: reference) -> bool:
        """Return whether this exact reference instance is marked as being resolved."""
        return id(ref) in self.__references_being_resolved

    def get_references_related_to_parent_object_stream(
        self, parent_object_stream_object_nr: int
    ) -> typing.List[reference]:
        """Return xref entries for objects stored in the given object stream.

        Return the entries in reverse registration order, or an empty list if none match.
        """
        refs: typing.List[reference] = []
        for xref_table_entry in self.__xref[::-1]:  # type: ignore[attr-defined]
            if (
                xref_table_entry.get_parent_stream_object_nr()
                == parent_object_stream_object_nr
            ):
                refs += [xref_table_entry]
        return refs

    def mark_reference_as_being_resolved(
        self, ref: reference
    ) -> "DocumentLevelFacadeVisitor":
        """Mark this exact reference instance as being resolved and return this visitor."""
        self.__references_being_resolved.add(id(ref))
        return self

    def replace_xref_target(self, original: PDFType, replacement: PDFType) -> None:
        """Replace an indirect object without changing its reference number.

        Keep the cached parse result in sync so later reads see the same object.
        """
        for ref in self.__xref:
            if ref.get_referenced_object() is not original:
                continue
            ref._reference__referenced_object = replacement  # type: ignore[attr-defined]
            offset = ref.get_byte_offset()
            if offset is not None and offset in self.__cache:
                cached = self.__cache[offset]
                if cached[0] is original:
                    self.__cache[offset] = replacement, cached[1]

    def visit(
        self, node: typing.Union[bytes, PDFType]
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Dispatch a document read to the first child that returns a result.

        Pass source bytes for the initial read, or pass an offset or reference for
        dispatch within the bound document. Return the child's result or None.
        """
        if (
            isinstance(self, DocumentLevelFacadeVisitor)
            and isinstance(node, bytes)
            and self.__source == b""
        ):
            self.__source = node
            self.__cache = {}
            node = 0
        if isinstance(node, int) and node in self.__cache:
            return self.__cache[node]
        # print(f'stack depth: {DocumentLevelFacadeVisitor.__get_stack_size()}, byte pos: {node}')
        for v in self.__visitors:
            if v is self:
                continue
            w = v.visit(node)
            if w is not None:
                # IF the object is more than 256 bytes
                # THEN store it in cache
                if (
                    isinstance(node, int)
                    and isinstance(w, tuple)
                    and len(w) == 2
                    and isinstance(w[1], int)
                    and abs(w[1] - node) > 256
                ):
                    self.__cache[node] = w
                # return
                return w
        # debug
        if isinstance(node, int):
            logger = logging.getLogger(__name__)
            logger.debug(
                f"Unable to map byte-sequence starting at {node} to a PDF object."
            )
        # default case
        return None

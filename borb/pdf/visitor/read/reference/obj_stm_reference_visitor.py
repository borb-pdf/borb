#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Resolve indirect references to objects stored in object streams."""

from __future__ import annotations

import typing

from borb.pdf.primitives import reference, stream
from borb.pdf.visitor.read.compression.decode_stream import decode_stream
from borb.pdf.visitor.read.reference.generic_reference_visitor import (
    GenericReferenceVisitor,
)

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType
    from borb.pdf.visitor.read.read_visitor import ReadVisitor


class ObjStmReferenceVisitor(GenericReferenceVisitor):
    """Resolve indirect references to objects stored in object streams."""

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

    def __get_references_related_to_parent_object_stream(
        self, object_nr: int
    ) -> typing.List[reference]:
        """Return cross-reference entries that refer to the same parent object stream."""
        return self.get_root().get_references_related_to_parent_object_stream(object_nr)  # type: ignore[attr-defined]

    def __go_to_pseudo_root_visitor_and_visit(
        self, b: bytes
    ) -> typing.Tuple[PDFType, int]:
        """Parse a stored object and bind its references to the containing document."""
        # build a copy of the DocumentLevelFacadeVisitor
        from borb.pdf.visitor.read.facade.obj_stream_level_facade_visitor import (
            ObjectStreamLevelFacadeVisitor,
        )

        obj_stm_root_visitor: ObjectStreamLevelFacadeVisitor = (
            ObjectStreamLevelFacadeVisitor()
        )

        # call visit
        retval_and_blank = obj_stm_root_visitor.visit(b)
        assert (
            retval_and_blank is not None
        ), "Could not parse an object stored in a PDF object stream."

        # find all references mentioned in the object
        objs_to_scan: typing.List[PDFType] = [retval_and_blank[0]]
        objs_scanned: typing.List[PDFType] = []
        refs_to_process: typing.List[reference] = []
        while len(objs_to_scan) > 0:
            obj_to_scan = objs_to_scan[0]
            objs_to_scan.pop(0)
            if obj_to_scan in objs_scanned:
                continue
            objs_scanned += [obj_to_scan]
            if isinstance(obj_to_scan, dict):
                for k, v in obj_to_scan.items():
                    if isinstance(v, reference):
                        obj_to_scan[k] = self.get_root().get_document_bound_reference(v)  # type: ignore[attr-defined]
                    objs_to_scan += [obj_to_scan[k]]
            if isinstance(obj_to_scan, list):
                for k in range(0, len(obj_to_scan)):
                    if isinstance(obj_to_scan[k], reference):
                        v = obj_to_scan[k]
                        obj_to_scan[k] = self.get_root().get_document_bound_reference(v)  # type: ignore[attr-defined]
                objs_to_scan += obj_to_scan
            if isinstance(obj_to_scan, reference):
                refs_to_process += [obj_to_scan]

        # filter out duplicates
        refs_to_process = list(set(refs_to_process))

        # filter out everything already being resolved
        refs_to_process = [x for x in refs_to_process if not self._is_being_resolved(x)]

        # lookup these references
        for ref in refs_to_process:
            self.go_to_root_visitor_and_visit(node=ref)  # type: ignore[arg-type]

        # return
        return retval_and_blank

    def _visit_from_object(
        self, node: reference
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Resolve an indirect reference by reading the objects in its parent object stream."""
        # look up (parent) stream object
        parent_stream_object_nr: typing.Optional[int] = (
            node.get_parent_stream_object_nr()
        )
        index_in_parent_stream: typing.Optional[int] = node.get_index_in_parent_stream()
        if parent_stream_object_nr is None:
            return None
        if index_in_parent_stream is None:
            return None

        # IF we are already resolving the reference
        # THEN do nothing and return
        if self._is_being_resolved(node):
            return node, -1

        # mark the reference as being resolved
        self._mark_as_being_resolved(node)

        # mark every reference derived from the same parent as being resolved
        for derived_ref in self.__get_references_related_to_parent_object_stream(
            object_nr=parent_stream_object_nr
        ):
            self._mark_as_being_resolved(derived_ref)

        # look up (parent) reference
        parent_ref: typing.Optional[reference] = self._get_document_bound_reference(
            reference(object_nr=parent_stream_object_nr, generation_nr=0)
        )

        # ensure the parent reference exists
        # fmt: off
        assert parent_ref is not None, f"Reference {node} points to a missing object stream: {parent_stream_object_nr} 0 R."
        # fmt: on

        # ensure the parent reference is a byte offset reference
        # fmt: off
        assert parent_ref.get_byte_offset() is not None, f"The object stream for reference {node} has no file offset."
        # fmt: on

        # fetch the underlying stream
        # fmt: off
        parent_ref_byte_offset: typing.Optional[int] = parent_ref.get_byte_offset()
        assert parent_ref_byte_offset is not None, f"The object stream for reference {node} has no file offset."
        parent_stream_obj_and_blank = self.go_to_root_visitor_and_visit(parent_ref_byte_offset)
        assert parent_stream_obj_and_blank is not None, f"Could not read the object stream for reference {node}."
        parent_stream_obj, _ = parent_stream_obj_and_blank
        assert isinstance(parent_stream_obj, stream), f"Expected an object stream for reference {node}."
        # fmt: on

        # decode the stream object
        decode_stream(parent_stream_obj)

        # read the header
        # fmt: off
        header_offset: int = parent_stream_obj.get("First", 0)
        object_stm_header: bytes = parent_stream_obj["DecodedBytes"][:header_offset]
        object_stm_bytes_without_header: bytes = parent_stream_obj["DecodedBytes"][header_offset:]
        # fmt: on

        # read the objects in the stream
        objs: typing.List[PDFType] = []
        while len(object_stm_bytes_without_header) > 0:

            # IF we see a space
            # THEN skip
            if object_stm_bytes_without_header[0:1] == b" ":
                object_stm_bytes_without_header = object_stm_bytes_without_header[1:]
                continue

            # IF we see a newline (\n\r)
            # THEN skip
            if object_stm_bytes_without_header[0:2] == b"\n\r":
                object_stm_bytes_without_header = object_stm_bytes_without_header[2:]
                continue
            if object_stm_bytes_without_header[0:2] == b"\r\n":
                object_stm_bytes_without_header = object_stm_bytes_without_header[2:]
                continue
            if object_stm_bytes_without_header[0:1] == b"\n":
                object_stm_bytes_without_header = object_stm_bytes_without_header[1:]
                continue
            if object_stm_bytes_without_header[0:1] == b"\r":
                object_stm_bytes_without_header = object_stm_bytes_without_header[1:]
                continue

            referenced_object_and_i = self.__go_to_pseudo_root_visitor_and_visit(
                object_stm_bytes_without_header
            )
            if referenced_object_and_i is None:
                break
            objs += [referenced_object_and_i[0]]
            object_stm_bytes_without_header = object_stm_bytes_without_header[
                referenced_object_and_i[1] :
            ]

        # set objects in xref
        for ref_to_update in self.__get_references_related_to_parent_object_stream(
            object_nr=parent_stream_object_nr
        ):
            try:
                ref_to_update._reference__referenced_object = objs[  # type: ignore[attr-defined]
                    ref_to_update.get_index_in_parent_stream()  # type: ignore[index]
                ]
            except:
                pass

        # return
        return node.get_referenced_object() or node, -1

    #
    # PUBLIC
    #

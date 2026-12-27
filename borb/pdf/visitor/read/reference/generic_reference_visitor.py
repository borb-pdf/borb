#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Provide shared infrastructure for reading and resolving indirect references."""

from __future__ import annotations

import typing

from borb.pdf.primitives import reference
from borb.pdf.visitor.read.read_visitor import ReadVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class GenericReferenceVisitor(ReadVisitor):
    """Provide shared infrastructure for reading and resolving indirect references."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    def _get_document_bound_reference(self, r: reference) -> typing.Optional[reference]:
        """Find the corresponding reference in the document's cross-reference table."""
        return self.get_root().get_document_bound_reference(r)  # type: ignore[attr-defined]

    def _is_being_resolved(self, r: reference) -> bool:
        """Check whether reference resolution is already in progress."""
        return self.get_root().get_reference_is_being_resolved(r)  # type: ignore[attr-defined]

    def _mark_as_being_resolved(self, r: reference) -> None:
        """Mark a reference before recursively reading its target."""
        return self.get_root().mark_reference_as_being_resolved(r)  # type: ignore[attr-defined]

    def _visit_from_bytes(
        self, node: typing.Union[int, PDFType]
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Read an indirect reference at the supplied offset and dispatch its resolution."""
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

        # ALWAYS swap out the reference for the document bound reference
        ref: typing.Optional[reference] = self._get_document_bound_reference(
            reference(object_nr=object_nr, generation_nr=generation_nr)
        )

        # IF the reference is not in use
        # THEN return None
        if ref is None:
            return (
                reference(
                    object_nr=object_nr, generation_nr=generation_nr, is_in_use=False
                ),
                i,
            )

        # Do not follow trailer references before detecting encryption.
        from borb.pdf.visitor.read.facade.document_level_facade_visitor import (
            DocumentLevelFacadeVisitor,
        )

        facade = self.get_root()
        if (
            isinstance(facade, DocumentLevelFacadeVisitor)
            and facade.is_probing_trailer()
        ):
            return ref, i

        # delegate
        referenced_object_and_blank = self._visit_from_object(node=ref)
        if referenced_object_and_blank is None:
            return None

        # return
        return referenced_object_and_blank[0], i

    def _visit_from_object(
        self, node: reference
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Return None so a concrete reference visitor can implement resolution."""
        return None

    #
    # PUBLIC
    #

    def visit(
        self, node: typing.Union[int, PDFType]
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Dispatch an indirect reference by byte offset or reference object.

        Return the handler's result, or None when the input is not handled.
        """
        if isinstance(node, int):
            return self._visit_from_bytes(node=node)
        if isinstance(node, reference):
            return self._visit_from_object(node=node)
        return None

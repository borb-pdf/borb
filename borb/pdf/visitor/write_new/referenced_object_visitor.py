#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write a referenced object in obj/endobj form."""

from __future__ import annotations

import typing

from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import reference, PDFType


class ReferencedObjectVisitor(WriteNewVisitor):
    """Write a referenced object in obj/endobj form."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def visit(self, node: typing.Any) -> typing.Optional[typing.Any]:
        """Write a referenced object in obj/endobj form.

        Return True if the visitor handled the node; otherwise, return False.
        """
        from borb.pdf.visitor.write_new.document_visitor import ReferencedObjectType

        if not isinstance(node, ReferencedObjectType):
            return False

        # unpack tuple
        ref: reference = node.reference  # type: ignore[attr-defined]
        obj: PDFType = node.object  # type: ignore[attr-defined]

        # Make sure the reference is pointing to the right byte offset.
        # We may need to do this if some other visitor edited the bytestream
        # between the moment when the object was started, and now (the moment when the object is being written).
        # InjectVersionAsCommentVisitor is an example of such a visitor.
        ref._reference__byte_offset = self.tell()  # type: ignore[attr-defined]

        # recurse
        self._append_bytes_or_str(
            f"{ref.get_object_nr()} {ref.get_generation_nr()} obj\n"
        )

        # recurse
        self.go_to_root_and_visit(obj)

        # newline
        self._append_newline_to_output_stream()

        # end object
        self._append_bytes_or_str("endobj\n\n")

        # return
        return True

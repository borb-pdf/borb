#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write the PDF header, indirect objects, cross-reference table, and trailer."""

import collections
import typing

from borb.pdf.document import Document
from borb.pdf.primitives import reference
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor

ReferencedObjectType = collections.namedtuple(
    "ReferencedObjectType", ["reference", "object"]
)


class DocumentVisitor(WriteNewVisitor):
    """Write the PDF header, indirect objects, cross-reference table, and trailer."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def visit(self, node: typing.Any) -> bool:
        """Write the PDF header, indirect objects, cross-reference table, and trailer.

        Return True if the visitor handled the node; otherwise, return False.
        """
        # check whether this is a document
        if not isinstance(node, Document):
            return False
        if "XRef" not in node:
            return False
        if len(node["XRef"]) == 0:
            return False
        if "Trailer" not in node:
            return False

        # write_new header
        self._append_bytes_or_str("%PDF-1.7\n")

        # write 4 bytes
        # fmt: off
        self._append_bytes_or_str(b"%")
        self._append_bytes_or_str(bytes([226, 227, 207, 211]))
        self._append_bytes_or_str(b"\n")
        # fmt: on

        # write_new objects
        xref: typing.List[reference] = node["XRef"]
        for i, xref_entry in enumerate(xref):

            # IF we are handling the special '0 65535 R'
            # THEN skip
            if (
                xref_entry.get_object_nr() == 0
                and xref_entry.get_generation_nr() == 65535
            ):
                continue

            # IF the xref entry is not in use
            # THEN don't write it
            if not xref_entry.is_in_use():
                continue

            # IF the xref entry does not have an associated object
            # THEN don't write it AND mark the object as 'not in use'
            if xref_entry.get_referenced_object() is None:
                xref[i] = reference(
                    object_nr=xref_entry.get_object_nr(),
                    generation_nr=xref_entry.get_generation_nr(),
                    byte_offset=65535,
                    referenced_object=None,
                    id=xref_entry.get_id(),
                    is_in_use=False,
                )
                continue

            # start obj
            xref[i] = reference(
                object_nr=xref_entry.get_object_nr(),
                generation_nr=xref_entry.get_generation_nr(),
                byte_offset=self.tell(),
                referenced_object=xref_entry.get_referenced_object(),
                id=xref_entry.get_id(),
            )

            # wrap in ReferencedObjectType
            obj = ReferencedObjectType(
                reference=xref[i],  # type: ignore[call-arg]
                object=xref[i].get_referenced_object(),  # type: ignore[call-arg]
            )

            # recurse
            self.go_to_root_and_visit(obj)  # type: ignore[arg-type]

        # The reader can include object 0 in XRef; write its free row only once.
        xref_entries = [entry for entry in xref if entry.get_object_nr() != 0]
        xref_tell: int = self.tell()
        self._append_bytes_or_str(b"xref\n")
        self._append_bytes_or_str(f"0 {len(xref_entries) + 1}\n")
        self._append_bytes_or_str("0000000000 65535 f\r\n")
        for xref_entry in xref_entries:
            self._append_bytes_or_str(
                f"{xref_entry.get_byte_offset():010d} 00000 n\r\n"
            )

        # write_new trailer
        self._append_bytes_or_str(b"trailer\n")
        self.go_to_root_and_visit(node["Trailer"])
        self._append_bytes_or_str(b"\n")

        # write_new xref
        self._append_bytes_or_str(b"startxref\n")

        # write_new
        self._append_bytes_or_str(f"{xref_tell}\n")

        # write_new EOF
        self._append_bytes_or_str(b"%%EOF\n")

        # return
        return True

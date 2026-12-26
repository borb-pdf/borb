#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write the PDF header, indirect objects, cross-reference table, and trailer."""

import collections
import typing

from borb.pdf.document import Document
from borb.pdf.primitives import name, reference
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
        # Other visitors handle nodes that are not documents.
        if not isinstance(node, Document):
            return False

        # The cross-reference table must be built before writing the document.
        if "XRef" not in node:
            return False
        if len(node["XRef"]) == 0:
            return False

        # The trailer identifies the document catalog and other root objects.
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

            # Object 0 is reserved and never written as an indirect object.
            if xref_entry.get_object_nr() == 0:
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

        # XRef entries can arrive in the order of multiple input sections.
        # A plain-text table is indexed by object number, not by list position.
        xref_by_object_nr: typing.Dict[int, reference] = {}
        for xref_entry in xref:
            # Write the reserved object 0 separately, even if it is in XRef.
            if xref_entry.get_object_nr() == 0:
                continue
            xref_by_object_nr[xref_entry.get_object_nr()] = xref_entry
        xref_size: int = max(xref_by_object_nr, default=0) + 1

        # Object 0 links to the first free object. Include gaps in the table
        # and link all free entries back to object 0.
        free_object_nrs: typing.List[int] = [0]
        for object_nr in range(1, xref_size):
            # A missing object number still needs a free row in the table.
            if object_nr not in xref_by_object_nr:
                free_object_nrs.append(object_nr)
                continue

            # Preserve the free entries that were already present in the input.
            if not xref_by_object_nr[object_nr].is_in_use():
                free_object_nrs.append(object_nr)

        # The last free entry points back to object 0.
        next_free_object: typing.Dict[int, int] = dict(
            zip(free_object_nrs, free_object_nrs[1:] + [0])
        )

        xref_tell: int = self.tell()
        self._append_bytes_or_str(b"xref\n")
        self._append_bytes_or_str(f"0 {xref_size}\n")
        for object_nr in range(xref_size):
            entry = xref_by_object_nr.get(object_nr)
            # Free rows contain the next free object number, not a byte offset.
            if object_nr in next_free_object:
                # Reserve object 0 and missing entries with generation 65535.
                generation_nr: int = 65535
                if entry is not None:
                    generation_nr = entry.get_generation_nr()
                self._append_bytes_or_str(
                    f"{next_free_object[object_nr]:010d} {generation_nr:05d} f\r\n"
                )
                continue

            # In-use rows point to the indirect objects written above.
            assert entry is not None
            byte_offset = entry.get_byte_offset()
            assert byte_offset is not None
            self._append_bytes_or_str(
                f"{byte_offset:010d} {entry.get_generation_nr():05d} n\r\n"
            )

        # A full rewrite has no previous XRef section or hybrid XRef stream.
        trailer = dict(node["Trailer"])
        trailer[name("Size")] = xref_size
        trailer.pop("Prev", None)
        trailer.pop("XRefStm", None)

        # An XRef-stream dictionary may have served as the input trailer.
        # Its stream-specific entries do not belong in a plain-text trailer.
        if trailer.get("Type") == "XRef":
            for key in ("Type", "W", "Index", "Length", "Filter", "DecodeParms"):
                trailer.pop(key, None)

        # write_new trailer
        self._append_bytes_or_str(b"trailer\n")
        self.go_to_root_and_visit(trailer)
        self._append_bytes_or_str(b"\n")

        # write_new xref
        self._append_bytes_or_str(b"startxref\n")

        # write_new
        self._append_bytes_or_str(f"{xref_tell}\n")

        # write_new EOF
        self._append_bytes_or_str(b"%%EOF\n")

        # return
        return True

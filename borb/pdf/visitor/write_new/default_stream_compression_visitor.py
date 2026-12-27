#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Apply Flate compression to eligible streams."""

from __future__ import annotations

import typing

from borb.pdf import Document
from borb.pdf.primitives import stream, name, reference
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.visitor.node_visitor import NodeVisitor


class DefaultStreamCompressionVisitor(WriteNewVisitor):
    """Apply Flate compression to eligible streams."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, root: typing.Optional[NodeVisitor] = None) -> None:
        """
        Initialize the DefaultStreamCompressionVisitor.

        :param root: Optional root visitor to start the traversal of the document.
        """
        super().__init__(root=root)
        self.__has_been_used: bool = False

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #
    def visit(self, node: typing.Any) -> typing.Optional[typing.Any]:
        """Apply default Flate compression to eligible streams in a document.

        Return True if the visitor handled the node; otherwise, return False.
        """
        if not isinstance(node, Document):
            return False
        if self.__has_been_used:
            return False

        import zlib

        for ref in node.get("XRef", []):
            if not isinstance(ref, reference):
                continue
            obj = ref.get_referenced_object()
            if not isinstance(obj, stream):
                continue
            if "DecodedBytes" not in obj:
                continue
            if (
                "Bytes" in obj
                and isinstance(obj.get("Bytes"), bytes)
                and len(obj.get("Bytes")) != 0  # type: ignore[arg-type]
            ):
                continue
            if "Filter" in obj and obj["Filter"] not in ["FL", "FlateDecode"]:
                continue

            # compression
            obj[name("Bytes")] = zlib.compress(obj["DecodedBytes"], level=9)
            obj[name("Filter")] = name("FlateDecode")
            obj[name("Length")] = len(obj["Bytes"])

        # call root
        self.__has_been_used = True
        super().go_to_root_and_visit(node=node)

        # return
        return True

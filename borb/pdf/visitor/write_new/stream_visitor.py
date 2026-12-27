#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write a PDF stream dictionary and its bytes to the output buffer."""

from __future__ import annotations

import typing

from borb.pdf.primitives import stream
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class StreamVisitor(WriteNewVisitor):
    """Write a PDF stream dictionary and its bytes to the output buffer."""

    __FORCE_COMPRESSION_WHEN_FILTER_IS_NOT_SET: bool = True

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
        """Write a PDF stream dictionary and its bytes to the output buffer.

        Return True if the visitor handled the node; otherwise, return False.
        """
        if not isinstance(node, stream):
            return False

        # start dictionary
        self._append_bytes_or_str("<<")

        # deflate the bytes
        deflated_bytes: bytes = node["Bytes"]

        # update /Length
        node["Length"] = len(deflated_bytes)

        # write_new pairs
        is_first_key: bool = True
        for k in sorted(node.keys()):

            # skip /Bytes
            if k == "Bytes":
                continue
            if k == "DecodedBytes":
                continue

            # Skip /Filter None
            if k == "Filter" and node[k] is None:
                continue

            # write_new key
            assert isinstance(k, str)
            if is_first_key:
                self._append_bytes_or_str(f"/{k}")
                self._append_space_to_output_stream()
                is_first_key = False
            else:
                self._append_space_to_output_stream()
                self._append_bytes_or_str(f"/{k}")
                self._append_space_to_output_stream()

            # write_new value
            v: PDFType = self.go_to_root_and_get_reference(node[k])
            self.go_to_root_and_visit(v)

        # end dictionary
        self._append_bytes_or_str(">>\n")

        # begin stream
        self._append_bytes_or_str("stream\n")

        # stream bytes
        self._append_bytes_or_str(deflated_bytes)

        # end stream
        self._append_bytes_or_str(b"\nendstream")

        # return
        return True

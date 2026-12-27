#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write a PDF dictionary to the output buffer."""

from __future__ import annotations

import typing

from borb.pdf.primitives import stream
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class DictVisitor(WriteNewVisitor):
    """Write a PDF dictionary to the output buffer."""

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
        """Write a PDF dictionary to the output buffer.

        Return True if the visitor handled the node; otherwise, return False.
        """
        # check whether we have a dict
        if not isinstance(node, dict):
            return False
        if isinstance(node, stream):
            return False

        # start dictionary
        self._append_bytes_or_str("<<")

        # write_new pairs
        for i, k in enumerate(sorted(node.keys())):

            # write_new key
            assert isinstance(k, str)
            if i == 0:
                self._append_bytes_or_str(f"/{k}")
                self._append_space_to_output_stream()
            else:
                self._append_space_to_output_stream()
                self._append_bytes_or_str(f"/{k}")
                self._append_space_to_output_stream()

            # write_new value
            v: PDFType = self.go_to_root_and_get_reference(node[k])
            self.go_to_root_and_visit(v)

        # end dictionary
        self._append_bytes_or_str(">>")

        # return
        return True

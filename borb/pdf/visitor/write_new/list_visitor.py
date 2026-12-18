#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write a PDF array to the output buffer."""

import typing

from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor


class ListVisitor(WriteNewVisitor):
    """Write a PDF array to the output buffer."""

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
        """Write a PDF array to the output buffer.

        Return True if the visitor handled the node; otherwise, return False.
        """
        # check whether we have a list
        if not isinstance(node, list):
            return False

        # start list
        self._append_bytes_or_str("[")

        # recurse
        N: int = len(node)
        for i in range(0, N):
            self.go_to_root_and_visit(self.go_to_root_and_get_reference(node[i]))
            if i != N - 1:
                self._append_space_to_output_stream()

        # end list
        self._append_bytes_or_str("]")

        # default
        return True

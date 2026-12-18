#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write a literal PDF string or name into the output buffer."""

import typing

from borb.pdf.primitives import name
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor


class StrVisitor(WriteNewVisitor):
    """Write a literal PDF string or name into the output buffer."""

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
        """Write a literal PDF string or name into the output buffer.

        Return True if the visitor handled the node; otherwise, return False.
        """
        if not isinstance(node, str):
            return False

        # name
        if isinstance(node, name):
            self._append_bytes_or_str(f"/{node}")
            return True

        # default
        self._append_bytes_or_str(f"({node})")
        return True

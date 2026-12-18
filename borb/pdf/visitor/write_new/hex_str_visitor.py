#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write a hexadecimal PDF string to the output buffer."""

import typing

from borb.pdf.primitives import hexstr
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor


class HexStrVisitor(WriteNewVisitor):
    """Write a hexadecimal PDF string to the output buffer."""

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
        """Write a hexadecimal PDF string to the output buffer.

        Return True if the visitor handled the node; otherwise, return False.
        """
        if not isinstance(node, hexstr):
            return False

        # default
        self._append_bytes_or_str(f"<{node}>")
        return True

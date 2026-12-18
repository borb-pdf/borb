#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write an integer in PDF syntax."""

import typing

from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor


class IntVisitor(WriteNewVisitor):
    """Write an integer in PDF syntax."""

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
        """Write an integer in PDF syntax.

        Return True if the visitor handled the node; otherwise, return False.
        """
        if not isinstance(node, int):
            return False

        # default
        self._append_bytes_or_str(str(node))
        return True

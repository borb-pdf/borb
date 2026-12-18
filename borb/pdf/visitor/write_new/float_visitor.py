#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write a floating-point number in PDF syntax."""

import typing

from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor


class FloatVisitor(WriteNewVisitor):
    """Write a floating-point number in PDF syntax."""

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
        """Write a floating-point number in PDF syntax.

        Return True if the visitor handled the node; otherwise, return False.
        """
        if not isinstance(node, float):
            return False

        # default
        self._append_bytes_or_str(str(round(node, 7)))
        return True

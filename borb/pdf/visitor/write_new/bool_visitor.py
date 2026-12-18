#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write a Boolean as the PDF keyword true or false."""

import typing

from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor


class BoolVisitor(WriteNewVisitor):
    """Write a Boolean as the PDF keyword true or false."""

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
        """Write a Boolean as the PDF keyword true or false.

        Return True if the visitor handled the node; otherwise, return False.
        """
        if not isinstance(node, bool):
            return False

        # default
        if node:
            self._append_bytes_or_str("true")
        else:
            self._append_bytes_or_str("false")
        return True

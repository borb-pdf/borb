#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write an indirect reference in object-number and generation-number form."""

import typing

from borb.pdf.primitives import reference
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor


class ReferenceVisitor(WriteNewVisitor):
    """Write an indirect reference in object-number and generation-number form."""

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
        """Write an indirect reference in object-number and generation-number form.

        Return True if the visitor handled the node; otherwise, return False.
        """
        if not isinstance(node, reference):
            return False

        # default
        self._append_bytes_or_str(
            f"{node.get_object_nr()} {node.get_generation_nr()} R"
        )
        return True

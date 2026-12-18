#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Provide a base interface for visiting PDF-related nodes."""

import typing


class NodeVisitor:
    """Provide a base interface for visiting PDF-related nodes."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def visit(self, node: typing.Any) -> typing.Optional[typing.Any]:
        """Decline the node without processing it.

        The default implementation returns False. Subclasses define their own
        accepted node types and result contracts.
        """
        return False

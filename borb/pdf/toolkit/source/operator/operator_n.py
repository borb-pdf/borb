#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'n' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class Operatorn(Operator):
    """Handler for the 'n' PDF operator.

    Clear the path without painting it.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def apply(
        self,
        operands: typing.List[PDFType],
        page: Page,
        source: Source,
    ) -> None:
        """Clear the path without painting it."""
        source.path = []
        pass

    def get_name(self) -> str:
        """Return the operator token 'n'."""
        return "n"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

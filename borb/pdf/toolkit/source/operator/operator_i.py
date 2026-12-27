#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'i' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class Operatori(Operator):
    """Handler for the 'i' PDF operator.

    Set the flatness tolerance.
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
        """Set the flatness tolerance."""
        assert isinstance(operands[0], float) or isinstance(operands[0], int)
        source.flatness_tolerance = operands[0]
        pass

    def get_name(self) -> str:
        """Return the operator token 'i'."""
        return "i"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

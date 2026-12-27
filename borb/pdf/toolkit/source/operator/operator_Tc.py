#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'Tc' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorTc(Operator):
    """Handler for the 'Tc' PDF operator.

    Set character spacing.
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
        """Set character spacing."""
        assert isinstance(operands[0], float) or isinstance(operands[0], int)
        source.character_spacing = operands[0]
        pass

    def get_name(self) -> str:
        """Return the operator token 'Tc'."""
        return "Tc"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

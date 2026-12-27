#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'Tr' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorTr(Operator):
    """Handler for the 'Tr' PDF operator.

    Set the text rendering mode.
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
        """Set the text rendering mode."""
        # Set text rendering mode
        assert isinstance(operands[0], int)
        source.text_rendering_mode = operands[0]
        pass

    def get_name(self) -> str:
        """Return the operator token 'Tr'."""
        return "Tr"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

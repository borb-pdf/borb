#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'd0' PDF operator.

The two operands specify the horizontal and vertical widths.
"""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class Operatord0(Operator):
    """Handler for the 'd0' PDF operator.

    In PDF, this operator is used to specify a Type 3 glyph width.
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
        """Validate the glyph width operands without updating glyph metrics."""
        assert isinstance(operands[0], float) or isinstance(operands[0], int)
        assert isinstance(operands[1], float) or isinstance(operands[1], int)
        wx: typing.Union[float, int] = operands[0]
        wy: typing.Union[float, int] = operands[1]
        # TODO
        pass

    def get_name(self) -> str:
        """Return the operator token 'd0'."""
        return "d0"

    def get_number_of_operands(self) -> int:
        """Return 2; this operator takes two operands."""
        return 2

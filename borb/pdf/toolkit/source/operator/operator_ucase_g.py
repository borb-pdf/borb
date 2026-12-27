#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'G' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.color.grayscale_color import GrayscaleColor
from borb.pdf.primitives import name
from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorG(Operator):
    """Handler for the 'G' PDF operator.

    Set the stroking color to a DeviceGray value.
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
        """Set the stroking color to a DeviceGray value."""
        assert isinstance(operands[0], float) or isinstance(operands[0], int)
        level: typing.Union[float, int] = operands[0]
        source.stroke_color_space = name("DeviceGray")
        source.stroke_color = GrayscaleColor(level)
        pass

    def get_name(self) -> str:
        """Return the operator token 'G'."""
        return "G"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

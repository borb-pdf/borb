#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'rg' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.color.rgb_color import RGBColor
from borb.pdf.primitives import name
from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class Operatorrg(Operator):
    """Handler for the 'rg' PDF operator.

    Set the nonstroking color to a DeviceRGB value.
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
        """Set the nonstroking color to a DeviceRGB value."""
        assert isinstance(operands[0], float) or isinstance(operands[0], int)
        assert isinstance(operands[1], float) or isinstance(operands[1], int)
        assert isinstance(operands[2], float) or isinstance(operands[2], int)
        red: typing.Union[float, int] = operands[0]
        green: typing.Union[float, int] = operands[1]
        blue: typing.Union[float, int] = operands[2]
        source.non_stroke_color_space = name("DeviceRGB")
        source.non_stroke_color = RGBColor(
            red=int(red * 255),
            green=int(green * 255),
            blue=int(blue * 255),
        )
        pass

    def get_name(self) -> str:
        """Return the operator token 'rg'."""
        return "rg"

    def get_number_of_operands(self) -> int:
        """Return 3; this operator takes three operands."""
        return 3

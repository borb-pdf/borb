#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'k' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.color.cmyk_color import CMYKColor
from borb.pdf.primitives import name
from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class Operatork(Operator):
    """Handler for the 'k' PDF operator.

    Set the nonstroking color to a DeviceCMYK value.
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
        """Set the nonstroking color to a DeviceCMYK value."""
        assert isinstance(operands[0], float) or isinstance(operands[0], int)
        assert isinstance(operands[1], float) or isinstance(operands[1], int)
        assert isinstance(operands[2], float) or isinstance(operands[2], int)
        assert isinstance(operands[3], float) or isinstance(operands[3], int)
        cyan: typing.Union[float, int] = operands[0]
        magenta: typing.Union[float, int] = operands[1]
        yellow: typing.Union[float, int] = operands[2]
        key: typing.Union[float, int] = operands[3]
        source.non_stroke_color_space = name("DeviceCMYK")
        source.non_stroke_color = CMYKColor(
            cyan=cyan, magenta=magenta, yellow=yellow, key=key
        )
        pass

    def get_name(self) -> str:
        """Return the operator token 'k'."""
        return "k"

    def get_number_of_operands(self) -> int:
        """Return 4; this operator takes four operands."""
        return 4

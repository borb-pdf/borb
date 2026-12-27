#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'cs' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.color.x11_color import X11Color
from borb.pdf.primitives import name
from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class Operatorcs(Operator):
    """Handler for the 'cs' PDF operator.

    Select the nonstroking color space.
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
        """Select the nonstroking color space."""
        assert isinstance(operands[0], name)
        source.non_stroke_color_space = operands[0]
        if operands[0] in ["DeviceGray", "DeviceRGB", "CalGray", "CalRGB"]:
            source.non_stroke_color = X11Color.BLACK
            return
        if operands[0] in ["DeviceCMYK"]:
            source.non_stroke_color = X11Color.BLACK
            return
        # TODO
        pass

    def get_name(self) -> str:
        """Return the operator token 'cs'."""
        return "cs"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

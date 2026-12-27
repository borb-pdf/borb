#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'scn' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class Operatorscn(Operator):
    """Handler for the 'scn' PDF operator.

    In PDF, this operator is used to set the nonstroking color in the current
    color space.
    """

    #
    # CONSTRUCTOR
    #

    def __init__(self, source: Source):
        """
        Initialize the 'scn' operator.

        This operator requires access to the active rendering Source because
        the number and interpretation of operands depend on the currently
        selected non-stroking color space in the graphics state.

        The Source instance provides access to:
        - The current graphics state
        - The active non-stroking color space
        - Validation context for operand count and color component semantics

        Since the 'scn' operator does not explicitly specify a color space
        (it uses the one already set in the graphics state), it must query
        the Source at execution time to determine how many operands are
        expected (e.g., 1 for DeviceGray, 3 for DeviceRGB, 4 for DeviceCMYK,
        or a color-space-defined component count for other spaces).

        :param source: The Source representing the page/content stream
                       currently being rendered. It provides access to
                       the graphics state, including the active
                       non-stroking color space.
        """
        self.__source = source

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
        """Set the nonstroking color for supported gray, RGB, or CMYK color spaces."""
        from borb.pdf.color.grayscale_color import GrayscaleColor
        from borb.pdf.color.rgb_color import RGBColor
        from borb.pdf.color.cmyk_color import CMYKColor

        if self.__source.non_stroke_color_space == "CalGray":
            assert isinstance(operands[0], int) or isinstance(operands[0], float)
            self.__source.non_stroke_color = GrayscaleColor(level=operands[0])
        if self.__source.non_stroke_color_space == "CalRGB":
            assert isinstance(operands[0], int) or isinstance(operands[0], float)
            assert isinstance(operands[1], int) or isinstance(operands[1], float)
            assert isinstance(operands[2], int) or isinstance(operands[2], float)
            self.__source.non_stroke_color = RGBColor(
                red=int(operands[0] * 255),
                green=int(operands[1] * 255),
                blue=int(operands[2] * 255),
            )
        if self.__source.non_stroke_color_space == "DeviceCMYK":
            assert isinstance(operands[0], int) or isinstance(operands[0], float)
            assert isinstance(operands[1], int) or isinstance(operands[1], float)
            assert isinstance(operands[2], int) or isinstance(operands[2], float)
            assert isinstance(operands[3], int) or isinstance(operands[3], float)
            self.__source.non_stroke_color = CMYKColor(
                cyan=operands[0],
                magenta=operands[1],
                yellow=operands[2],
                key=operands[3],
            )
        if self.__source.non_stroke_color_space == "DeviceGray":
            assert isinstance(operands[0], int) or isinstance(operands[0], float)
            self.__source.non_stroke_color = GrayscaleColor(level=operands[0])
        if self.__source.non_stroke_color_space == "DeviceRGB":
            assert isinstance(operands[0], int) or isinstance(operands[0], float)
            assert isinstance(operands[1], int) or isinstance(operands[1], float)
            assert isinstance(operands[2], int) or isinstance(operands[2], float)
            self.__source.non_stroke_color = RGBColor(
                red=int(operands[0] * 255),
                green=int(operands[1] * 255),
                blue=int(operands[2] * 255),
            )
        # TODO
        pass

    def get_name(self) -> str:
        """Return the operator token 'scn'."""
        return "scn"

    def get_number_of_operands(self) -> int:
        """Return the operand count for the current nonstroking color space."""
        if self.__source.non_stroke_color_space == "CalGray":
            return 1
        if self.__source.non_stroke_color_space == "CalRGB":
            return 3
        if self.__source.non_stroke_color_space == "DeviceCMYK":
            return 4
        if self.__source.non_stroke_color_space == "DeviceGray":
            return 1
        if self.__source.non_stroke_color_space == "DeviceRGB":
            return 3
        # TODO
        return 0

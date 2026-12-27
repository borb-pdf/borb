#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'd1' PDF operator.

The six operands specify two widths and the bounding-box coordinates.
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


class Operatord1(Operator):
    """Handler for the 'd1' PDF operator.

    In PDF, this operator is used to specify a Type 3 glyph width and bounding
    box.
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
        """Validate the width and bounding box operands without updating glyph metrics."""
        assert isinstance(operands[0], float) or isinstance(operands[0], int)
        assert isinstance(operands[1], float) or isinstance(operands[1], int)
        assert isinstance(operands[2], float) or isinstance(operands[2], int)
        assert isinstance(operands[3], float) or isinstance(operands[3], int)
        assert isinstance(operands[4], float) or isinstance(operands[4], int)
        assert isinstance(operands[5], float) or isinstance(operands[5], int)
        wx: typing.Union[float, int] = operands[0]
        wy: typing.Union[float, int] = operands[1]
        llx: typing.Union[float, int] = operands[2]
        lly: typing.Union[float, int] = operands[3]
        urx: typing.Union[float, int] = operands[4]
        ury: typing.Union[float, int] = operands[5]
        # TODO
        pass

    def get_name(self) -> str:
        """Return the operator token 'd1'."""
        return "d1"

    def get_number_of_operands(self) -> int:
        """Return 6; this operator takes six operands."""
        return 6

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'Tm' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorTm(Operator):
    """Handler for the 'Tm' PDF operator.

    Set the text and text-line matrices.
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
        """Set the text and text-line matrices."""
        assert isinstance(operands[0], float) or isinstance(operands[0], int)
        assert isinstance(operands[1], float) or isinstance(operands[1], int)
        assert isinstance(operands[2], float) or isinstance(operands[2], int)
        assert isinstance(operands[3], float) or isinstance(operands[3], int)
        assert isinstance(operands[4], float) or isinstance(operands[4], int)
        assert isinstance(operands[5], float) or isinstance(operands[5], int)
        a: typing.Union[float, int] = operands[0]
        b: typing.Union[float, int] = operands[1]
        c: typing.Union[float, int] = operands[2]
        d: typing.Union[float, int] = operands[3]
        e: typing.Union[float, int] = operands[4]
        f: typing.Union[float, int] = operands[5]
        source.text_matrix = [
            [a, b, 0.0],
            [c, d, 0.0],
            [e, f, 1.0],
        ]
        source.text_line_matrix = [
            [a, b, 0.0],
            [c, d, 0.0],
            [e, f, 1.0],
        ]
        pass

    def get_name(self) -> str:
        """Return the operator token 'Tm'."""
        return "Tm"

    def get_number_of_operands(self) -> int:
        """Return 6; this operator takes six operands."""
        return 6

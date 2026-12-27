#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'Td' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorTd(Operator):
    """Handler for the 'Td' PDF operator.

    Move the text-line matrix by an offset and update the text matrix.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __mul(
        m0: typing.List[typing.List[float]], m1: typing.List[typing.List[float]]
    ) -> typing.List[typing.List[float]]:
        return [
            [
                m0[0][0] * m1[0][0] + m0[0][1] * m1[1][0] + m0[0][2] * m1[2][0],
                m0[0][0] * m1[0][1] + m0[0][1] * m1[1][1] + m0[0][2] * m1[2][1],
                m0[0][0] * m1[0][2] + m0[0][1] * m1[1][2] + m0[0][2] * m1[2][2],
            ],
            [
                m0[1][0] * m1[0][0] + m0[1][1] * m1[1][0] + m0[1][2] * m1[2][0],
                m0[1][0] * m1[0][1] + m0[1][1] * m1[1][1] + m0[1][2] * m1[2][1],
                m0[1][0] * m1[0][2] + m0[1][1] * m1[1][2] + m0[1][2] * m1[2][2],
            ],
            [
                m0[2][0] * m1[0][0] + m0[2][1] * m1[1][0] + m0[2][2] * m1[2][0],
                m0[2][0] * m1[0][1] + m0[2][1] * m1[1][1] + m0[2][2] * m1[2][1],
                m0[2][0] * m1[0][2] + m0[2][1] * m1[1][2] + m0[2][2] * m1[2][2],
            ],
        ]

    #
    # PUBLIC
    #

    def apply(
        self,
        operands: typing.List[PDFType],
        page: Page,
        source: Source,
    ) -> None:
        """Move the text-line matrix by an offset and update the text matrix."""
        assert isinstance(operands[0], float) or isinstance(operands[0], int)
        assert isinstance(operands[1], float) or isinstance(operands[1], int)
        tx: typing.Union[float, int] = operands[0]
        ty: typing.Union[float, int] = operands[1]
        source.text_line_matrix = self.__mul(
            m0=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [tx, ty, 1.0]],
            m1=source.text_line_matrix,
        )
        import copy

        source.text_matrix = copy.deepcopy(source.text_line_matrix)
        pass

    def get_name(self) -> str:
        """Return the operator token 'Td'."""
        return "Td"

    def get_number_of_operands(self) -> int:
        """Return 2; this operator takes two operands."""
        return 2

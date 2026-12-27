#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'cm' PDF operator.

The six operands specify an affine transformation.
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


class Operatorcm(Operator):
    """Handler for the 'cm' PDF operator.

    Concatenate a matrix with the current transformation matrix.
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
        """Concatenate a matrix with the current transformation matrix."""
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
        # With row vectors, the new matrix maps into the existing user space.
        source.transformation_matrix = Operatorcm.__mul(
            [[a, b, 0], [c, d, 0], [e, f, 1]],
            source.transformation_matrix,
        )
        pass

    def get_name(self) -> str:
        """Return the operator token 'cm'."""
        return "cm"

    def get_number_of_operands(self) -> int:
        """Return 6; this operator takes six operands."""
        return 6

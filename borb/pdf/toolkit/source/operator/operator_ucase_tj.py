#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'TJ' PDF operator.

In PDF, numeric operands adjust the text position in thousandths of a
text-space unit. This handler adjusts the horizontal text position.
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


class OperatorTJ(Operator):
    """Handler for the 'TJ' PDF operator.

    Show text strings with spacing adjustments from an array.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __apply_Tj(page: Page, source: Source, text_to_render: str):
        """Dispatch text through the registered Tj operator."""
        Tj_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "Tj"]),
            None,
        )
        assert Tj_operator is not None
        Tj_operator.apply(
            page=page,
            source=source,
            operands=[text_to_render],
        )
        pass

    @staticmethod
    def __mul(
        m0: typing.List[typing.List[float]], m1: typing.List[typing.List[float]]
    ) -> typing.List[typing.List[float]]:
        """Multiply two matrices used in text positioning."""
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
        """Show text strings with spacing adjustments from an array."""
        assert isinstance(operands[0], typing.List)
        array_to_render: typing.List = operands[0]
        for operand in array_to_render:
            if isinstance(operand, str):
                self.__apply_Tj(page=page, source=source, text_to_render=operand)
            if isinstance(operand, float) or isinstance(operand, int):
                tx: float = (
                    -operand
                    * 0.001
                    * source.font_size
                    * (source.horizontal_scaling * 0.01)
                )
                ty: float = 0.0
                source.text_matrix = OperatorTJ.__mul(
                    [
                        [1.0, 0.0, 0.0],
                        [0.0, 1.0, 0.0],
                        [tx, ty, 1.0],
                    ],
                    source.text_matrix,
                )
        pass

    def get_name(self) -> str:
        """Return the operator token 'TJ'."""
        return "TJ"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'm' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class Operatorm(Operator):
    """Handler for the 'm' PDF operator.

    Start a new subpath at the transformed point.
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
        """Start a new subpath at the transformed point."""
        assert isinstance(operands[0], float) or isinstance(operands[0], int)
        assert isinstance(operands[1], float) or isinstance(operands[1], int)
        x: typing.Union[float, int] = operands[0]
        y: typing.Union[float, int] = operands[1]

        # apply the transformation matrix
        matrix: typing.List[typing.List[float]] = source.transformation_matrix
        x_transformed: float = x * matrix[0][0] + y * matrix[1][0] + matrix[2][0]
        y_transformed: float = x * matrix[0][1] + y * matrix[1][1] + matrix[2][1]

        # append to path
        source.path += [
            [
                (
                    (x_transformed, y_transformed),
                    (x_transformed, y_transformed),
                )
            ]
        ]

    def get_name(self) -> str:
        """Return the operator token 'm'."""
        return "m"

    def get_number_of_operands(self) -> int:
        """Return 2; this operator takes two operands."""
        return 2

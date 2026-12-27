#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'BT' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorBT(Operator):
    """Handler for the 'BT' PDF operator.

    Initialize the text and text-line matrices.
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
        """Initialize the text and text-line matrices."""
        source.text_matrix = [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
        ]
        source.text_line_matrix = [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
        ]
        pass

    def get_name(self) -> str:
        """Return the operator token 'BT'."""
        return "BT"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

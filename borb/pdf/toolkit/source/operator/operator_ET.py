#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'ET' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorET(Operator):
    """Handler for the 'ET' PDF operator.

    In PDF, this operator is used to end a text object.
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
        """Reset the text and text-line matrices to the identity matrix."""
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
        """Return the operator token 'ET'."""
        return "ET"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

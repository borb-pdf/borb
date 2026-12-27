#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'S' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorS(Operator):
    """Handler for the 'S' PDF operator.

    Stroke and clear the current path.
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
        """Stroke and clear the current path."""
        while len(source.path) > 0:
            source.stroke(
                line_width=source.line_width,
                shape=source.path[0],
                stroke_color=source.stroke_color,
            )
            source.path.pop(0)
        pass

    def get_name(self) -> str:
        """Return the operator token 'S'."""
        return "S"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

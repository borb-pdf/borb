#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'f' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
        PointType,
    )


class Operatorf(Operator):
    """Handler for the 'f' PDF operator.

    Close open subpaths, fill using the nonzero winding rule, and clear the
    path.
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
        """Close open subpaths, fill using the nonzero winding rule, and clear the path."""
        for i in range(0, len(source.path)):
            p0: PointType = source.path[i][0][0]
            pn: PointType = source.path[i][-1][-1]
            d: float = (p0[0] - pn[0]) ** 2 + (p0[1] - pn[1]) ** 2
            if d < 1 * 10**-5:
                continue
            source.path[i] += [(pn, p0)]
        while len(source.path) > 0:
            source.fill(
                fill_color=source.non_stroke_color,
                shape=source.path[0],
                use_even_odd_rule=False,
            )
            source.path.pop(0)
        pass

    def get_name(self) -> str:
        """Return the operator token 'f'."""
        return "f"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

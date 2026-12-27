#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'h' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class Operatorh(Operator):
    """Handler for the 'h' PDF operator.

    Close the current subpath.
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
        """Close the current subpath."""
        if len(source.path) == 0:
            return
        p0 = source.path[-1][0][0]
        pn = source.path[-1][-1][-1]
        d: float = (p0[0] - pn[0]) ** 2 + (p0[1] - pn[1]) ** 2
        if d < 1 * 10**-5:
            return
        source.path[-1] += [(pn, p0)]
        source.path += []

    def get_name(self) -> str:
        """Return the operator token 'h'."""
        return "h"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

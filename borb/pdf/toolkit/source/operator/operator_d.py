#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'd' PDF operator.

The operands are a dash-length array and a dash phase.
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


class Operatord(Operator):
    """Handler for the 'd' PDF operator.

    Set the line dash array and phase.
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
        """Set the line dash array and phase."""
        assert isinstance(operands[0], typing.List)
        assert isinstance(operands[1], int) or isinstance(operands[1], float)
        source.dash_array = operands[0]  # type: ignore[assignment] # TODO: parametrized generics can not be used with instance and class checks
        source.dash_phase = int(operands[1])
        pass

    def get_name(self) -> str:
        """Return the operator token 'd'."""
        return "d"

    def get_number_of_operands(self) -> int:
        """Return 2; this operator takes two operands."""
        return 2

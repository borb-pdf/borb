#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'TL' PDF operator.

PDF leading is expressed in unscaled text-space units.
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


class OperatorTL(Operator):
    """Handler for the 'TL' PDF operator.

    In PDF, this operator is used to set text leading.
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
        """Set the text leading on the source."""
        assert isinstance(operands[0], (int, float))
        source.leading = operands[0]
        pass

    def get_name(self) -> str:
        """Return the operator token 'TL'."""
        return "TL"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

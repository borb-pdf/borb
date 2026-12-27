#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'BMC' PDF operator.

A tag identifies the sequence, which ends at the matching EMC.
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


class OperatorBMC(Operator):
    """Handler for the 'BMC' PDF operator.

    In PDF, this operator is used to begin a marked-content sequence.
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
        """Accept the marker without starting a marked-content sequence."""
        # TODO
        pass

    def get_name(self) -> str:
        """Return the operator token 'BMC'."""
        return "BMC"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

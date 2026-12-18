#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'EI' PDF operator."""

import typing

from borb.pdf.page import Page
from borb.pdf.primitives import PDFType
from borb.pdf.toolkit.source.operator.operator import Operator
from borb.pdf.toolkit.source.operator.source import (
    Source,
)


class OperatorEI(Operator):
    """Handler for the 'EI' PDF operator.

    In PDF, this operator is used to end an inline image.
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
        """Accept the inline image end marker without changing source state."""
        # TODO
        pass

    def get_name(self) -> str:
        """Return the operator token 'EI'."""
        return "EI"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

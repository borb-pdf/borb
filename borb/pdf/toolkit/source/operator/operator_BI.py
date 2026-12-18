#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'BI' PDF operator."""

import typing

from borb.pdf.page import Page
from borb.pdf.primitives import PDFType
from borb.pdf.toolkit.source.operator.operator import Operator
from borb.pdf.toolkit.source.operator.source import (
    Source,
)


class OperatorBI(Operator):
    """Handler for the 'BI' PDF operator.

    In PDF, this operator is used to begin an inline image.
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
        """Accept the inline image marker without parsing the image."""
        # TODO
        pass

    def get_name(self) -> str:
        """Return the operator token 'BI'."""
        return "BI"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

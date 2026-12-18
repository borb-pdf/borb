#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'Tf' PDF operator.

The two operands are a font resource name and a text size.
"""

import typing

from borb.pdf.page import Page
from borb.pdf.primitives import PDFType, name
from borb.pdf.toolkit.source.operator.operator import Operator
from borb.pdf.toolkit.source.operator.source import (
    Source,
)


class OperatorTf(Operator):
    """Handler for the 'Tf' PDF operator.

    Select a font from the page resources and set its size.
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
        """Select a font from the page resources and set its size."""
        assert isinstance(operands[0], name)
        assert isinstance(operands[1], float) or isinstance(operands[1], int)
        source.font = page.get("Resources", {}).get("Font", {}).get(operands[0], None)
        source.font_size = operands[1]
        pass

    def get_name(self) -> str:
        """Return the operator token 'Tf'."""
        return "Tf"

    def get_number_of_operands(self) -> int:
        """Return 2; this operator takes two operands."""
        return 2

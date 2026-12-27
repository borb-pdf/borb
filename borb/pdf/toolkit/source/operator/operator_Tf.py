#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'Tf' PDF operator.

The two operands are a font resource name and a text size.
"""

from __future__ import annotations

import typing

from borb.pdf.primitives import name
from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorTf(Operator):
    """Handler for the 'Tf' PDF operator.

    Select a font from the active resources and set its size.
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
        """Select a font from the active resources and set its size."""
        assert isinstance(operands[0], name)
        assert isinstance(operands[1], float) or isinstance(operands[1], int)
        from borb.pdf.font.font import Font

        # The text-showing operator validates which font types it supports.
        source.font = typing.cast(
            Font, source.get_resource(resource_name=operands[0], resource_type="Font")
        )
        source.font_size = operands[1]
        pass

    def get_name(self) -> str:
        """Return the operator token 'Tf'."""
        return "Tf"

    def get_number_of_operands(self) -> int:
        """Return 2; this operator takes two operands."""
        return 2

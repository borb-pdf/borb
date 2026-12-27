#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'ri' PDF operator."""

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


class Operatorri(Operator):
    """Handler for the 'ri' PDF operator.

    Set the color rendering intent.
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
        """Set the color rendering intent."""
        assert isinstance(operands[0], name)
        source.color_rendering_intent = operands[0]
        pass

    def get_name(self) -> str:
        """Return the operator token 'ri'."""
        return "ri"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

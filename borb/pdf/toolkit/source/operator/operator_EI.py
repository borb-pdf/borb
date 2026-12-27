#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'EI' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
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
        """Accept the EI marker; OperatorBI consumes it with the image."""
        pass

    def get_name(self) -> str:
        """Return the operator token 'EI'."""
        return "EI"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

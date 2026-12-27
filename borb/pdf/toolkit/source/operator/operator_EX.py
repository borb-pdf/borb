#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'EX' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorEX(Operator):
    """Handler for the 'EX' PDF operator.

    Leave a compatibility section.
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
        """Leave a compatibility section."""
        source.is_in_compatibility_section = False
        pass

    def get_name(self) -> str:
        """Return the operator token 'EX'."""
        return "EX"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'BX' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorBX(Operator):
    """Handler for the 'BX' PDF operator.

    Enter a compatibility section.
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
        """Enter a compatibility section."""
        source.is_in_compatibility_section = True
        pass

    def get_name(self) -> str:
        """Return the operator token 'BX'."""
        return "BX"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

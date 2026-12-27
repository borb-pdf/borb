#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'MP' PDF operator."""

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


class OperatorMP(Operator):
    """Handler for the 'MP' PDF operator.

    In PDF, this operator is used to mark a point in the content stream.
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
        """Validate the marked-content tag without emitting a point."""
        assert isinstance(operands[0], name)
        # TODO
        pass

    def get_name(self) -> str:
        """Return the operator token 'MP'."""
        return "MP"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'EMC' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorEMC(Operator):
    """Handler for the 'EMC' PDF operator.

    In PDF, this operator is used to end a marked-content sequence.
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
        """Accept the marker without updating marked-content state."""
        # TODO
        pass

    def get_name(self) -> str:
        """Return the operator token 'EMC'."""
        return "EMC"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

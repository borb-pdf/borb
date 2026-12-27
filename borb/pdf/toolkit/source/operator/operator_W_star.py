#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'W*' PDF operator.

In PDF, the clipping update takes effect when the path ends.
"""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorWStar(Operator):
    """Handler for the 'W*' PDF operator.

    In PDF, this operator is used to clip to the current path using the even-
    odd rule.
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
        """Accept the clipping operator without modifying the clipping path."""
        # TODO
        pass

    def get_name(self) -> str:
        """Return the operator token 'W*'."""
        return "W*"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

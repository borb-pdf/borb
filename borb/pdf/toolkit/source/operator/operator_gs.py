#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'gs' PDF operator.

The operand names an entry in the ExtGState resources.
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


class Operatorgs(Operator):
    """Handler for the 'gs' PDF operator.

    In PDF, this operator is used to apply a named graphics state parameter
    dictionary.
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
        """Accept the operator without applying the named graphics state."""
        # TODO
        pass

    def get_name(self) -> str:
        """Return the operator token 'gs'."""
        return "gs"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

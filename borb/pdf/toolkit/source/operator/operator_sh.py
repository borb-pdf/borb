#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'sh' PDF operator.

The operand names an entry in the Shading resources.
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


class Operatorsh(Operator):
    """Handler for the 'sh' PDF operator.

    In PDF, this operator is used to paint a named shading.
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
        """Accept the operator without rendering shading."""
        # TODO
        pass

    def get_name(self) -> str:
        """Return the operator token 'sh'."""
        return "sh"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

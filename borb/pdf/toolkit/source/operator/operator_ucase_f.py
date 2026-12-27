#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'F' PDF operator.

This is an alias for f.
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


class OperatorF(Operator):
    """Handler for the 'F' PDF operator.

    Fill the path using the nonzero winding rule.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __apply_f(page: Page, source: Source):
        """Dispatch the nonzero-winding fill operator for the current path."""
        f_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "f"]),
            None,
        )
        assert f_operator is not None
        f_operator.apply(
            page=page,
            source=source,
            operands=[],
        )

    #
    # PUBLIC
    #

    def apply(
        self,
        operands: typing.List[PDFType],
        page: Page,
        source: Source,
    ) -> None:
        """Fill the path using the nonzero winding rule."""
        OperatorF.__apply_f(page=page, source=source)
        pass

    def get_name(self) -> str:
        """Return the operator token 'F'."""
        return "F"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

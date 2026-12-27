#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'b' PDF operator.

This operation combines h and B.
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


class Operatorb(Operator):
    """Handler for the 'b' PDF operator.

    Close the current subpath, fill using the nonzero winding rule, and stroke.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __apply_B(page: Page, source: Source):
        B_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "B"]),
            None,
        )
        assert B_operator is not None
        B_operator.apply(
            operands=[],
            page=page,
            source=source,
        )

    @staticmethod
    def __apply_h(page: Page, source: Source):
        h_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "h"]),
            None,
        )
        assert h_operator is not None
        h_operator.apply(
            operands=[],
            page=page,
            source=source,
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
        """Close the current subpath, fill using the nonzero winding rule, and stroke."""
        Operatorb.__apply_h(
            page=page,
            source=source,
        )
        Operatorb.__apply_B(
            page=page,
            source=source,
        )
        pass

    def get_name(self) -> str:
        """Return the operator token 'b'."""
        return "b"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

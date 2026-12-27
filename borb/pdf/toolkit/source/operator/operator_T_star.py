#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'T*' PDF operator.

This operation uses an offset of (0, -leading).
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


class OperatorTStar(Operator):
    """Handler for the 'T*' PDF operator.

    Move to the next text line using the current leading.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __apply_Td(
        page: Page,
        source: Source,
        tx: float,
        ty: float,
    ):
        Td_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "Td"]),
            None,
        )
        assert Td_operator is not None
        Td_operator.apply(
            operands=[tx, ty],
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
        """Move to the next text line using the current leading."""
        OperatorTStar.__apply_Td(
            page=page,
            source=source,
            tx=0,
            ty=-source.leading,
        )
        pass

    def get_name(self) -> str:
        """Return the operator token 'T*'."""
        return "T*"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

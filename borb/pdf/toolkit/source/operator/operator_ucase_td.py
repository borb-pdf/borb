#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'TD' PDF operator.

PDF defines this operation as setting leading to -ty and then applying Td.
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


class OperatorTD(Operator):
    """Handler for the 'TD' PDF operator.

    In PDF, this operator is used to set leading and move the text position by
    an offset.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __apply_TL(leading: typing.Union[float, int], page: Page, source: Source):
        """Dispatch the operator that sets text leading."""
        TL_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "TL"]),
            None,
        )
        assert TL_operator is not None
        TL_operator.apply(
            page=page,
            source=source,
            operands=[leading],
        )
        pass

    @staticmethod
    def __apply_Td(
        page: Page,
        source: Source,
        tx: typing.Union[float, int],
        ty: typing.Union[float, int],
    ):
        """Dispatch the operator that moves the text position."""
        Td_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "Td"]),
            None,
        )
        assert Td_operator is not None
        Td_operator.apply(
            page=page,
            source=source,
            operands=[tx, ty],
        )
        pass

    #
    # PUBLIC
    #

    def apply(
        self,
        operands: typing.List[PDFType],
        page: Page,
        source: Source,
    ) -> None:
        """Set the text leading and move the text position."""
        assert isinstance(operands[0], float) or isinstance(operands[0], int)
        assert isinstance(operands[1], float) or isinstance(operands[1], int)
        tx: typing.Union[float, int] = operands[0]
        ty: typing.Union[float, int] = operands[1]
        self.__apply_TL(
            leading=-ty,
            page=page,
            source=source,
        )
        self.__apply_Td(page=page, source=source, tx=tx, ty=ty)
        pass

    def get_name(self) -> str:
        """Return the operator token 'TD'."""
        return "TD"

    def get_number_of_operands(self) -> int:
        """Return 2; this operator takes two operands."""
        return 2

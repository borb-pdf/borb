#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 're' PDF operator.

The operands specify the origin, width, and height.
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


class Operatorre(Operator):
    """Handler for the 're' PDF operator.

    Append a transformed rectangle to the path.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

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
        pass

    @staticmethod
    def __apply_l(
        page: Page,
        source: Source,
        x: float,
        y: float,
    ):
        l_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "l"]),
            None,
        )
        assert l_operator is not None
        l_operator.apply(
            operands=[x, y],
            page=page,
            source=source,
        )
        pass

    @staticmethod
    def __apply_m(
        page: Page,
        source: Source,
        x: float,
        y: float,
    ):
        m_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "m"]),
            None,
        )
        assert m_operator is not None
        m_operator.apply(
            operands=[x, y],
            page=page,
            source=source,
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
        """Append a transformed rectangle to the path."""
        assert isinstance(operands[0], float) or isinstance(operands[0], int)
        assert isinstance(operands[1], float) or isinstance(operands[1], int)
        assert isinstance(operands[2], float) or isinstance(operands[2], int)
        assert isinstance(operands[3], float) or isinstance(operands[3], int)
        x: typing.Union[float, int] = operands[0]
        y: typing.Union[float, int] = operands[1]
        width: typing.Union[float, int] = operands[2]
        height: typing.Union[float, int] = operands[3]
        Operatorre.__apply_m(
            page=page,
            source=source,
            x=x,
            y=y,
        )
        Operatorre.__apply_l(
            page=page,
            source=source,
            x=x + width,
            y=y,
        )
        Operatorre.__apply_l(
            page=page,
            source=source,
            x=x + width,
            y=y + height,
        )
        Operatorre.__apply_l(
            page=page,
            source=source,
            x=x,
            y=y + height,
        )
        Operatorre.__apply_h(page=page, source=source)
        pass

    def get_name(self) -> str:
        """Return the operator token 're'."""
        return "re"

    def get_number_of_operands(self) -> int:
        """Return 4; this operator takes four operands."""
        return 4

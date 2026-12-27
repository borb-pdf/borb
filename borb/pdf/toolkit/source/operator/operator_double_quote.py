#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the '"' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.primitives import hexstr
from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import Source


class OperatorDoubleQuote(Operator):
    """Handler for the '"' PDF operator.

    Set word and character spacing, move to the next line, and show text.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __apply_Tc(
        page: Page,
        source: Source,
        tc: float,
    ):
        Tc_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "Tc"]),
            None,
        )
        assert Tc_operator is not None
        Tc_operator.apply(
            operands=[tc],
            page=page,
            source=source,
        )

    @staticmethod
    def __apply_Tw(page: Page, source: Source, tw: float):
        Tw_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "Tw"]),
            None,
        )
        assert Tw_operator is not None
        Tw_operator.apply(
            operands=[tw],
            page=page,
            source=source,
        )

    @staticmethod
    def __apply_single_quote(page: Page, source: Source, text_to_render: str):
        single_quote_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "'"]),
            None,
        )
        assert single_quote_operator is not None
        single_quote_operator.apply(
            operands=[text_to_render],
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
        """Set word and character spacing, move to the next line, and show text."""
        assert isinstance(operands[0], float) or isinstance(operands[0], int)
        assert isinstance(operands[1], float) or isinstance(operands[1], int)
        assert isinstance(operands[2], str) or isinstance(operands[2], hexstr)
        OperatorDoubleQuote.__apply_Tw(page=page, source=source, tw=operands[0])
        OperatorDoubleQuote.__apply_Tc(page=page, source=source, tc=operands[1])
        OperatorDoubleQuote.__apply_single_quote(
            page=page, source=source, text_to_render=operands[2]
        )

    def get_name(self) -> str:
        """Return the operator token '"'."""
        return '"'

    def get_number_of_operands(self) -> int:
        """Return 3; this operator takes three operands."""
        return 3

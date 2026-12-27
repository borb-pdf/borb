#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the "'" PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.primitives import hexstr
from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import Source


class OperatorSingleQuote(Operator):
    """Handler for the "'" PDF operator.

    Move to the next text line and show text.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __apply_T_star(
        page: Page,
        source: Source,
    ):
        T_star_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "T*"]),
            None,
        )
        assert T_star_operator is not None
        T_star_operator.apply(
            operands=[],
            page=page,
            source=source,
        )

    @staticmethod
    def __apply_Tj(
        page: Page,
        source: Source,
        text_to_render: str,
    ):
        Tj_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "Tj"]),
            None,
        )
        assert Tj_operator is not None
        Tj_operator.apply(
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
        """Move to the next text line and show text."""
        assert isinstance(operands[0], str) or isinstance(operands[0], hexstr)
        OperatorSingleQuote.__apply_T_star(page=page, source=source)
        OperatorSingleQuote.__apply_Tj(
            page=page, source=source, text_to_render=operands[0]
        )

    def get_name(self) -> str:
        """Return the operator token "'"."""
        return "'"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'B' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorB(Operator):
    """Handler for the 'B' PDF operator.

    Fill the path using the nonzero winding rule, then stroke it.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __apply_S(page: Page, source: Source):
        """Dispatch the stroke operator for the current path."""
        S_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "S"]),
            None,
        )
        assert S_operator is not None
        S_operator.apply(
            page=page,
            source=source,
            operands=[],
        )
        pass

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
        """Fill the path using the nonzero winding rule, then stroke it."""
        import copy

        path_duplicate = copy.deepcopy(source.path)
        OperatorB.__apply_f(source=source, page=page)

        source.path = path_duplicate
        OperatorB.__apply_S(source=source, page=page)

    def get_name(self) -> str:
        """Return the operator token 'B'."""
        return "B"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

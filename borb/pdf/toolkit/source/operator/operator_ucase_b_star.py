#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'B*' PDF operator."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorBStar(Operator):
    """Handler for the 'B*' PDF operator.

    Fill the path using the even-odd rule, then stroke it.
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
            operands=[],
            page=page,
            source=source,
        )
        pass

    @staticmethod
    def __apply_f_star(page: Page, source: Source):
        """Dispatch the even-odd fill operator for the current path."""
        f_star_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "f*"]),
            None,
        )
        assert f_star_operator is not None
        f_star_operator.apply(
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
        """Fill the path using the even-odd rule, then stroke it."""
        import copy

        path_duplicate = copy.deepcopy(source.path)
        OperatorBStar.__apply_f_star(page=page, source=source)
        source.path = path_duplicate
        OperatorBStar.__apply_S(page=page, source=source)
        pass

    def get_name(self) -> str:
        """Return the operator token 'B*'."""
        return "B*"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

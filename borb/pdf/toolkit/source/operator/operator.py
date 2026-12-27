#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define the base class for PDF content-stream operator handlers."""

from __future__ import annotations

import typing

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import Source


class Operator:
    """Base class for handlers of PDF content-stream operators."""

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
        """Apply the operator to the source state or emit events.

        The base implementation does nothing. Override it in concrete handlers.

        :param operands: Parsed operands in content-stream order.
        :param page: Page whose content is being processed.
        :param source: Processor holding the current graphics and text state.
        """
        pass

    def get_name(self) -> str:
        """Return the operator token, or an empty string in the base implementation."""
        return ""

    def get_number_of_operands(self) -> int:
        """Return the expected operand count, which defaults to zero."""
        return 0

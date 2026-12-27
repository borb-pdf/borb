#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Observe text operands before the standard Tj operator decodes them."""

from __future__ import annotations

import typing

from borb.pdf.primitives import name
from borb.pdf.toolkit.source.operator.operator_Tj import OperatorTj

if typing.TYPE_CHECKING:
    from borb.pdf.font.font import Font
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import Source


class WrappedOperatorTj(OperatorTj):
    """Report the active font and text operand, then render normally."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, on_text: typing.Callable[[Font, str], None]) -> None:
        """Register a callback that receives the font and parsed operand."""
        super().__init__()
        self.__on_text = on_text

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
        """Report non-empty text before handing it to the real Tj operator."""
        # Only report actual text strings with a selected font. PDF names
        # are also str instances but are not text-showing operands.
        font = source.font
        if operands and font is not None:
            text = operands[0]
            if isinstance(text, str) and not isinstance(text, name) and text:
                self.__on_text(font, text)

        # Always delegate to Tj so rendering and text advancement are unchanged.
        super().apply(operands=operands, page=page, source=source)

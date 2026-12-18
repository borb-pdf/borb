#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Collect characters used by each font in a page content stream."""

import typing

from borb.pdf.font.font import Font
from borb.pdf.font.subsetting.wrapped_operator_Tj import WrappedOperatorTj
from borb.pdf.primitives import hexstr
from borb.pdf.toolkit.source.operator.source import Source


class FontUsagePipe(Source):
    """Collect unique characters from text operands, grouped by font identity."""

    #
    # CONSTRUCTOR
    #

    def __init__(self) -> None:
        """Initialize the collector and wrap the Tj operator."""
        super().__init__()
        self.__font_usage: typing.Dict[int, typing.Tuple[Font, typing.Set[str]]] = {}
        self.operators = [
            (
                WrappedOperatorTj(on_text=self.__record_text)
                if operator.get_name() == "Tj"
                else operator
            )
            for operator in self.operators
        ]

    #
    # PRIVATE
    #

    def __record_text(self, font: Font, text: str) -> None:
        """Record the characters shown by a text operand."""
        _, chars = self.__font_usage.setdefault(id(font), (font, set()))
        if not isinstance(text, hexstr):
            chars.update(text)
            return

        if font.get("Encoding") not in ("Identity-H", "Identity-V"):
            raise ValueError("Unsupported encoding for a hexadecimal text operand.")

        data = text.to_bytes()
        if len(data) % 2:
            raise ValueError("Expected two-byte character codes in the text operand.")

        for offset in range(0, len(data), 2):
            code = int.from_bytes(data[offset : offset + 2], "big")
            character = font.get_character(code)
            if character is None or character == "\ufffd":
                raise ValueError(f"Font cannot map character code {code:#06x}.")
            chars.update(character)

    #
    # PUBLIC
    #

    def get_fonts_and_chars(self) -> typing.List[typing.Tuple[Font, typing.List[str]]]:
        """Return each font with its sorted, unique characters."""
        return [(font, sorted(chars)) for font, chars in self.__font_usage.values()]

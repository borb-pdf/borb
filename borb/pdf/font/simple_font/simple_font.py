#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Measure text using PDF simple-font metrics."""

import typing

from borb.pdf.font.font import Font
from borb.pdf.primitives import name


class SimpleFont(Font):
    """Provide single-byte font metrics and character mappings."""

    #
    # CONSTRUCTOR
    #

    def __init__(self):
        """Initialize the common font dictionary and character-code caches."""
        super().__init__()

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_width(
        self,
        text: str,
        character_spacing: float = 0,
        font_size: float = 12,
        word_spacing: float = 0,
    ) -> int:
        """Measure the text advance in points and round up.

        :param text: Text to measure.
        :param character_spacing: Additional spacing between characters before scaling.
        :param font_size: Font size in points.
        :param word_spacing: Additional spacing for spaces before scaling.
        """
        # first char
        first_char: int = self.get("FirstChar", 0)

        # last char
        last_char: int = self.get("LastChar", 255)

        # widths
        widths: typing.List[int] = self.get("Widths", [])

        # missing_width
        missing_width: int = self.get("FontDescriptor", {}).get("MissingWidth", 0)

        # look up individual character codes
        # fmt: off
        character_codes: typing.List[int] = [self.get_character_code(c) for c in text]
        # fmt: on

        # look up character width
        character_width: typing.List[float] = [
            (widths[c - first_char] if first_char <= c <= last_char else missing_width)
            for c in character_codes
        ]
        character_width = [w / 1000 for w in character_width]

        # apply character spacing
        character_width = [(w + character_spacing) for w in character_width]
        character_width[-1] -= character_spacing

        # apply word spacing
        character_width = [
            (w + word_spacing) if text[i] == " " else w
            for i, w in enumerate(character_width)
        ]

        # apply font size
        import math

        return math.ceil(sum(character_width) * font_size)

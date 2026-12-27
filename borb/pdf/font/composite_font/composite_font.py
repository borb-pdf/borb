#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Measure text using a composite font's descendant font."""

from __future__ import annotations

from borb.pdf.font.adobe_glyph_list import AdobeGlyphList
from borb.pdf.font.cmap import CMap
from borb.pdf.font.font import Font

import typing

if typing.TYPE_CHECKING:
    from borb.pdf.font.composite_font.cid_type_0_font import CIDType0Font


class CompositeFont(Font):
    """Represent a PDF font backed by a descendant CID font."""

    #
    # CONSTRUCTOR
    #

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
        """Measure text using the font's first descendant.

        Map characters to CID and glyph-name pairs before measuring.
        """
        descendant_font: CIDType0Font = self["DescendantFonts"][0]

        # delegate to DescendantFonts
        return descendant_font.get_width(
            text=[
                (
                    self.get_character_code(c),
                    AdobeGlyphList.ADOBE_CHARACTER_TO_CHARACTER_NAME.get(c, ".notdef"),
                )
                for c in text
            ],
            character_spacing=character_spacing,
            font_size=font_size,
            word_spacing=word_spacing,
        )

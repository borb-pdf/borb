#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Collect characters and glyph IDs used by fonts in a page content stream."""

from __future__ import annotations

import typing

from borb.pdf.font.subsetting.wrapped_operator_Tj import WrappedOperatorTj
from borb.pdf.primitives import hexstr
from borb.pdf.toolkit.source.operator.source import Source

if typing.TYPE_CHECKING:
    from borb.pdf.font.font import Font


class FontUsagePipe(Source):
    """Collect text usage keyed by the identity of each font."""

    #
    # CONSTRUCTOR
    #

    def __init__(self) -> None:
        """Initialize the dictionaries and wrap the Tj operator."""
        super().__init__()
        self.__chars_by_font_id: typing.Dict[int, typing.Set[str]] = {}
        self.__glyph_ids_by_font_id: typing.Dict[
            int, typing.Optional[typing.Set[int]]
        ] = {}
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

    @staticmethod
    def __has_identity_glyph_ids(font: Font) -> bool:
        """Check whether character codes can be used as original TrueType glyph IDs."""
        descendants = font.get("DescendantFonts")

        # A composite font must provide one descendant dictionary.
        if not isinstance(descendants, list):
            return False
        if len(descendants) != 1:
            return False
        descendant = descendants[0]
        if not isinstance(descendant, dict):
            return False

        # Only CIDFontType2 represents the TrueType outlines we can subset.
        if descendant.get("Subtype") != "CIDFontType2":
            return False

        # An explicit non-Identity mapping would require CID-to-GID conversion.
        return descendant.get("CIDToGIDMap") == "Identity"

    def __record_text(self, font: Font, text: str) -> None:
        """Record characters and, where possible, the original glyph IDs."""
        font_id = id(font)
        chars = self.__chars_by_font_id.setdefault(font_id, set())

        # Literal text provides Unicode characters, but not verified glyph IDs.
        if not isinstance(text, hexstr):
            chars.update(text)
            self.__glyph_ids_by_font_id[font_id] = None
            return

        if font.get("Encoding") not in ("Identity-H", "Identity-V"):
            raise ValueError("Unsupported encoding for a hexadecimal text operand.")

        data = text.to_bytes()
        if len(data) % 2:
            raise ValueError("Expected two-byte character codes in the text operand.")

        # Only an Identity-mapped TrueType descendant lets us treat each CID
        # as an original glyph ID. Other fonts still contribute characters.
        glyph_ids: typing.Optional[typing.Set[int]] = None
        if self.__has_identity_glyph_ids(font):
            glyph_ids = self.__glyph_ids_by_font_id.setdefault(font_id, set())
        else:
            self.__glyph_ids_by_font_id[font_id] = None

        for offset in range(0, len(data), 2):
            code = int.from_bytes(data[offset : offset + 2], "big")
            character = font.get_character(code)
            # Reject codes that have no Unicode mapping.
            if character is None:
                raise ValueError(f"Font cannot map character code {code:#06x}.")

            # The replacement character also indicates an unsuccessful mapping.
            if character == "\ufffd":
                raise ValueError(f"Font cannot map character code {code:#06x}.")
            chars.update(character)
            if glyph_ids is not None:
                glyph_ids.add(code)

    #
    # PUBLIC
    #

    def get_chars_by_font_id(self) -> typing.Dict[int, typing.List[str]]:
        """Return sorted, unique characters keyed by font identity."""
        return {
            font_id: sorted(chars) for font_id, chars in self.__chars_by_font_id.items()
        }

    def get_glyph_ids_by_font_id(
        self,
    ) -> typing.Dict[int, typing.Optional[typing.List[int]]]:
        """Return sorted glyph IDs, or None where glyph usage is incomplete."""
        return {
            font_id: sorted(glyph_ids) if glyph_ids is not None else None
            for font_id, glyph_ids in self.__glyph_ids_by_font_id.items()
        }

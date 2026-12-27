#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Represent Type 3 font dictionaries and their glyph metrics."""

import typing

from borb.pdf.font.simple_font.simple_font import SimpleFont
from borb.pdf.primitives import name, stream


class Type3Font(SimpleFont):
    """Provide Type 3 font metrics and access to glyph content streams."""

    #
    # CONSTRUCTOR
    #

    def __init__(self) -> None:
        """Set the PDF font subtype to Type3."""
        super().__init__()
        self[name("Subtype")] = name("Type3")

    #
    # PRIVATE
    #

    def __get_font_matrix(self) -> typing.List[float]:
        """Return the transformation from glyph space to text space."""
        matrix = self.get("FontMatrix")
        # A Type 3 font normally supplies its own matrix. Use the conventional
        # thousandths-of-an-em scale only when that information is missing.
        if not isinstance(matrix, list):
            return [0.001, 0, 0, 0.001, 0, 0]
        if len(matrix) != 6:
            return [0.001, 0, 0, 0.001, 0, 0]
        if not all(isinstance(value, (int, float)) for value in matrix):
            return [0.001, 0, 0, 0.001, 0, 0]
        return [float(value) for value in matrix]

    def __get_glyph_name(self, character_code: int) -> typing.Optional[name]:
        """Return the encoded glyph name, independently of its Unicode mapping."""
        if not 0 <= character_code <= 255:
            return None

        encoding = self.get("Encoding")
        if isinstance(encoding, dict):
            # The Differences array overrides names in the base encoding.
            differences = encoding.get("Differences", [])
            current_code = -1
            glyph_name: typing.Optional[name] = None
            if isinstance(differences, list):
                for entry in differences:
                    if isinstance(entry, int):
                        current_code = entry
                        continue
                    if not isinstance(entry, str):
                        continue
                    if current_code < 0:
                        continue
                    if current_code == character_code:
                        glyph_name = name(entry)
                    current_code += 1
            if glyph_name is not None:
                return glyph_name
            encoding = encoding.get("BaseEncoding")

        # Type 3 glyphs are keyed by names. Do not reverse-map Unicode
        # characters, because different codes can have the same Unicode value.
        if not isinstance(encoding, str):
            return None
        from borb.pdf.font.common_font_encondings import CommonFontEncodings

        encodings = {
            "MacRomanEncoding": CommonFontEncodings.MACROMAN_CHARACTER_CODE_TO_CHARACTER_NAME,
            "MacExpertEncoding": CommonFontEncodings.MACEXPERT_CHARACTER_CODE_TO_CHARACTER_NAME,
            "StandardEncoding": CommonFontEncodings.STANDARD_ENCODING_CHARACTER_CODE_TO_CHARACTER_NAME,
            "Symbol": CommonFontEncodings.SYMBOL_CHARACTER_CODE_TO_CHARACTER_NAME,
            "WinAnsiEncoding": CommonFontEncodings.WINANSI_CHARACTER_CODE_TO_CHARACTER_NAME,
            "ZapfDingbats": CommonFontEncodings.ZAPFDINGBATS_CHARACTER_CODE_TO_CHARACTER_NAME,
        }
        code_to_name = encodings.get(encoding)
        if code_to_name is None:
            return None
        mapped_name = code_to_name.get(character_code)
        if mapped_name is None:
            return None
        return name(mapped_name)

    def __get_glyph_stream(self, character_code: int) -> typing.Optional[stream]:
        """Return the glyph's original CharProcs stream without executing it."""
        char_procs = self.get("CharProcs")
        if not isinstance(char_procs, dict):
            return None
        glyph_name = self.__get_glyph_name(character_code=character_code)
        if glyph_name is None:
            return None
        glyph = char_procs.get(glyph_name)
        if not isinstance(glyph, stream):
            return None
        return glyph

    #
    # PUBLIC
    #

    def get_glyph_width(self, character_code: int) -> float:
        """Return the horizontal advance in thousandths of a text-space unit."""
        first_char = self.get("FirstChar", 0)
        last_char = self.get("LastChar", 255)
        # Type 3 widths outside the declared range are zero, not MissingWidth.
        if not isinstance(first_char, int):
            return 0.0
        if not isinstance(last_char, int):
            return 0.0
        if not first_char <= character_code <= last_char:
            return 0.0
        widths = self.get("Widths", [])
        if not isinstance(widths, list):
            return 0.0
        index = character_code - first_char
        if not 0 <= index < len(widths):
            return 0.0

        # Type 3 widths are in glyph space, rather than in thousandths of
        # text space. Only the horizontal component contributes to the text
        # advance, even when FontMatrix rotates the glyph.
        width = widths[index]
        if not isinstance(width, (int, float)):
            return 0.0
        return float(width) * self.__get_font_matrix()[0] * 1000

    def get_width(
        self,
        text: str,
        character_spacing: float = 0,
        font_size: float = 12,
        word_spacing: float = 0,
    ) -> int:
        """Measure text using Type 3 widths and the font matrix, rounded up."""
        import math

        if not text:
            return 0
        width = 0.0
        for character in text:
            character_code = self.get_character_code(character)
            width += self.get_glyph_width(character_code=character_code) / 1000
            if character == " ":
                width += word_spacing

        # Match the spacing convention of the existing simple-font API.
        width += (len(text) - 1) * character_spacing
        return math.ceil(width * font_size)

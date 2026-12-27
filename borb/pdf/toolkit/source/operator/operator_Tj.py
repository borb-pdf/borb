#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'Tj' PDF operator.

The string contains character codes interpreted through the active font.
Horizontal glyph advances are calculated in text space before transformation.
"""

from __future__ import annotations

import typing

from borb.pdf.font.composite_font.composite_font import CompositeFont
from borb.pdf.font.simple_font.simple_font import SimpleFont
from borb.pdf.font.simple_font.type_3_font import Type3Font
from borb.pdf.primitives import hexstr
from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.font.font import Font
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorTj(Operator):
    """Handler for the 'Tj' PDF operator.

    Decode and show a text string, then advance the text position.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __cross(
        m: typing.List[typing.List[float]], v: typing.List[float]
    ) -> typing.List[float]:
        x: float = v[0]
        y: float = v[1]
        z: float = v[2]
        x2 = x * m[0][0] + y * m[1][0] + z * m[2][0]
        y2 = x * m[0][1] + y * m[1][1] + z * m[2][1]
        z2 = x * m[0][2] + y * m[1][2] + z * m[2][2]
        return [x2, y2, z2]

    @staticmethod
    def __get_glyph_width(font: Font, code: int) -> float:
        """Return the width of an encoded glyph in thousandths of an em."""
        # Type 3 widths need the font matrix before the ordinary text scaling.
        if isinstance(font, Type3Font):
            return font.get_glyph_width(character_code=code)

        if isinstance(font, SimpleFont):
            widths = font.get("Widths") or []
            index = code - font.get("FirstChar", 0)
            if 0 <= index < len(widths):
                return float(widths[index])
            if not widths:
                # The standard fourteen fonts supply their own built-in metrics.
                try:
                    return float(
                        font.get_width(text=font.get_character(code), font_size=1000)
                    )
                except (IndexError, KeyError, ValueError):
                    pass
            return float((font.get("FontDescriptor") or {}).get("MissingWidth", 0))

        if isinstance(font, CompositeFont):
            descendants = font.get("DescendantFonts") or []
            if not descendants:
                return 0.0
            descendant = descendants[0]
            widths = descendant.get("W") or []

            # A CID width table contains either a starting CID and a list
            # of widths, or an inclusive CID range and a uniform width.
            i = 0
            while i + 1 < len(widths):
                first = widths[i]
                if not isinstance(first, int):
                    break
                values = widths[i + 1]
                if isinstance(values, list):
                    if first <= code < first + len(values):
                        return float(values[code - first])
                    i += 2
                    continue
                # The CID width range is incomplete; stop reading this table.
                if i + 2 >= len(widths):
                    break

                # The range width must be numeric in the supported representation.
                if not isinstance(values, int):
                    break
                if first <= code <= values:
                    return float(widths[i + 2])
                i += 3
            return float(descendant.get("DW", 1000))

        return 0.0

    @staticmethod
    def __mul(
        m0: typing.List[typing.List[float]], m1: typing.List[typing.List[float]]
    ) -> typing.List[typing.List[float]]:
        """Multiply two matrices used to transform text coordinates."""
        assert len(m0) == 3 and all(
            [len(r) == 3 for r in m0]
        ), "'m0' must be a 3 × 3 matrix."
        assert len(m1) == 3 and all(
            [len(r) == 3 for r in m1]
        ), "'m1' must be a 3 × 3 matrix."
        return [
            [
                m0[0][0] * m1[0][0] + m0[0][1] * m1[1][0] + m0[0][2] * m1[2][0],
                m0[0][0] * m1[0][1] + m0[0][1] * m1[1][1] + m0[0][2] * m1[2][1],
                m0[0][0] * m1[0][2] + m0[0][1] * m1[1][2] + m0[0][2] * m1[2][2],
            ],
            [
                m0[1][0] * m1[0][0] + m0[1][1] * m1[1][0] + m0[1][2] * m1[2][0],
                m0[1][0] * m1[0][1] + m0[1][1] * m1[1][1] + m0[1][2] * m1[2][1],
                m0[1][0] * m1[0][2] + m0[1][1] * m1[1][2] + m0[1][2] * m1[2][2],
            ],
            [
                m0[2][0] * m1[0][0] + m0[2][1] * m1[1][0] + m0[2][2] * m1[2][0],
                m0[2][0] * m1[0][1] + m0[2][1] * m1[1][1] + m0[2][2] * m1[2][1],
                m0[2][0] * m1[0][2] + m0[2][1] * m1[1][2] + m0[2][2] * m1[2][2],
            ],
        ]

    @staticmethod
    def __unescape_special_chars_in_ascii_mode(s: str) -> str:
        s2: str = ""
        i: int = 0
        while i < len(s):
            if s[i:].startswith("\\n"):
                s2 += "\n"
                i += 2
                continue
            if s[i:].startswith("\\r"):
                s2 += "\r"
                i += 2
                continue
            if s[i:].startswith("\\t"):
                s2 += "\t"
                i += 2
                continue
            if s[i:].startswith("\\b"):
                s2 += "\b"
                i += 2
                continue
            if s[i:].startswith("\\f"):
                s2 += "\f"
                i += 2
                continue
            if s[i:].startswith("\\("):
                s2 += "("
                i += 2
                continue
            if s[i:].startswith("\\)"):
                s2 += ")"
                i += 2
                continue

            # Handle octal escape sequences (\000 - \377)
            if s[i] == "\\" and i + 1 < len(s) and s[i + 1] in "01234567":
                j = i + 1
                octal_digits = ""
                while j < len(s) and len(octal_digits) < 3 and s[j] in "01234567":
                    octal_digits += s[j]
                    j += 1
                s2 += chr(int(octal_digits, 8))  # Convert octal to character
                i = j  # Move past the octal sequence
                continue

            # default
            s2 += s[i]
            i += 1

        # return
        return s2

    #
    # PUBLIC
    #

    def apply(
        self,
        operands: typing.List[PDFType],
        page: Page,
        source: Source,
    ) -> None:
        """Decode and show a text string, then advance the text position."""
        assert isinstance(operands[0], str)

        # Decode the raw character codes, keeping their byte lengths.
        font = source.font
        assert isinstance(font, (SimpleFont, CompositeFont))
        # A hexstr already contains the encoded character bytes. A literal
        # string may still contain PDF escapes that need to be interpreted.
        if isinstance(operands[0], hexstr):
            data = operands[0].to_bytes()
        else:
            text_operand = OperatorTj.__unescape_special_chars_in_ascii_mode(
                operands[0]
            )
            data = text_operand.encode("latin-1")
        codes: typing.List[typing.Tuple[int, int]] = []
        if isinstance(font, SimpleFont):
            codes = [(code, 1) for code in data]
        else:
            i = 0
            while i < len(data):
                if i + 1 < len(data):
                    code = int.from_bytes(data[i : i + 2], "big")
                    # Identity encodings always use two-byte character codes.
                    if font.get("Encoding") in ("Identity-H", "Identity-V"):
                        codes.append((code, 2))
                        i += 2
                        continue

                    # For other composite fonts, try a mapped two-byte code
                    # when the original operand was hexadecimal.
                    if isinstance(operands[0], hexstr):
                        if font.get_character(code) not in ("\ufffd", None):
                            codes.append((code, 2))
                            i += 2
                            continue
                # No two-byte mapping was selected; consume one byte.
                codes.append((data[i], 1))
                i += 1

        # An empty operand neither paints text nor advances the text matrix.
        if not codes:
            return

        # The text matrix and CTM map text-space distances into page space.
        matrix = OperatorTj.__mul(source.text_matrix, source.transformation_matrix)
        horizontal_scale = source.horizontal_scaling / 100
        advance: float = 0.0
        left: float = 0.0
        right: float = 0.0
        text: typing.List[str] = []
        glyph_positions: typing.List[typing.Tuple[float, float]] = []
        widths: typing.Dict[int, float] = {}

        for code, byte_count in codes:
            character = font.get_character(code)
            text.append(character)
            origin = OperatorTj.__cross(matrix, [advance, source.text_rise, 1])
            glyph_positions.extend([(origin[0], origin[1])] * len(character))

            # For Identity-H, character codes are CIDs. Keep using the code
            # instead of reverse-mapping Unicode text, which can be ambiguous.
            if code not in widths:
                widths[code] = OperatorTj.__get_glyph_width(font, code)
            glyph_width = widths[code] * source.font_size / 1000 * horizontal_scale
            left = min(left, advance, advance + glyph_width)
            right = max(right, advance, advance + glyph_width)

            # Character and word spacing are already in text-space units.
            # Word spacing applies to a single-byte code 32 only.
            spacing = source.character_spacing
            if code == 32 and byte_count == 1:
                spacing += source.word_spacing
            advance += glyph_width + spacing * horizontal_scale

        # Transform the four corners of the typographic text rectangle.
        corners = [
            OperatorTj.__cross(matrix, [x, y, 1])
            for x in (left, right)
            for y in (source.text_rise, source.text_rise + source.font_size)
        ]
        x = min(v[0] for v in corners)
        y = min(v[1] for v in corners)
        width = max(v[0] for v in corners) - x
        height = max(v[1] for v in corners) - y

        # Emit a single event per text operand, including individual origins.
        source.text(
            fill_color=source.non_stroke_color,
            font_size=abs(source.font_size)
            * (matrix[1][0] ** 2 + matrix[1][1] ** 2) ** 0.5,
            font=font,
            height=height,
            s="".join(text),
            stroke_color=source.stroke_color,
            text_rendering_mode=source.text_rendering_mode,
            width=width,
            x=x,
            y=y,
            glyph_positions=glyph_positions,
        )

        # Advance in text space, then apply the text matrix basis. Do not
        # use the rounded width of the page-space rectangle.
        source.text_matrix[2][0] += advance * source.text_matrix[0][0]
        source.text_matrix[2][1] += advance * source.text_matrix[0][1]

    def get_name(self) -> str:
        """Return the operator token 'Tj'."""
        return "Tj"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'Tj' PDF operator.

The string contains character codes interpreted through the active font.
The event bounds assume horizontal, nonrotated text.
"""

import typing

from borb.pdf.font.composite_font.composite_font import CompositeFont
from borb.pdf.font.simple_font.simple_font import SimpleFont
from borb.pdf.page import Page
from borb.pdf.primitives import PDFType, hexstr
from borb.pdf.toolkit.source.operator.operator import Operator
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
    def __mul(
        m0: typing.List[typing.List[float]], m1: typing.List[typing.List[float]]
    ) -> typing.List[typing.List[float]]:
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

        # Determine text being rendered
        text_being_rendered: typing.Optional[str] = None
        if isinstance(source.font, SimpleFont):
            unescaped_operand: bytes = b""
            if isinstance(operands[0], hexstr):
                unescaped_operand = operands[0].to_bytes()
            if isinstance(operands[0], str) and not isinstance(operands[0], hexstr):
                # fmt: off
                unescaped_operand = OperatorTj.__unescape_special_chars_in_ascii_mode(operands[0]).encode("latin-1")
                # fmt: on
            text_being_rendered = "".join(
                [source.font.get_character(c) for c in unescaped_operand]
            )

        if isinstance(source.font, CompositeFont):
            if isinstance(operands[0], hexstr):
                i: int = 0
                hexstr_as_bytes: bytes = operands[0].to_bytes()
                while i < len(hexstr_as_bytes):
                    # IF a two byte code is present to map the next two (hex) bytes to a char
                    # THEN use this two byte code
                    if i < len(hexstr_as_bytes) - 1:
                        two_byte_code: int = (
                            hexstr_as_bytes[i] * 256 + hexstr_as_bytes[i + 1]
                        )
                        if source.font.get_character(two_byte_code) not in ["�", None]:  # type: ignore[attr-defined]
                            text_being_rendered = (text_being_rendered or "") + source.font.get_character(  # type: ignore[attr-defined, operator]
                                two_byte_code
                            )
                            i += 2
                            continue

                    # default (single byte code)
                    text_being_rendered = (text_being_rendered or "") + source.font.get_character(hexstr_as_bytes[i])  # type: ignore[attr-defined, operator]
                    i += 1

            if isinstance(operands[0], str) and not isinstance(operands[0], hexstr):
                # fmt: off
                unescaped_operand = OperatorTj.__unescape_special_chars_in_ascii_mode(operands[0]).encode("latin-1")
                text_being_rendered = "".join([source.font.get_character(c) for c in unescaped_operand])
                # fmt: on

        assert text_being_rendered is not None

        # Determine width
        width: float = 0.0
        if isinstance(source.font, SimpleFont):
            assert text_being_rendered is not None
            width = (
                source.font.get_width(
                    font_size=1000,
                    text=text_being_rendered,
                    character_spacing=source.character_spacing,
                    word_spacing=source.word_spacing,
                )
                / 1000
            )

        # Determine corner points
        # fmt: off
        mtx = OperatorTj.__mul(source.text_matrix, source.transformation_matrix)
        mtx[0][0] *= source.font_size
        mtx[1][1] *= source.font_size
        bottom_left_corner = OperatorTj.__cross(mtx, [0, source.text_rise, 1])
        bottom_right_corner = OperatorTj.__cross(mtx,[width, source.text_rise, 1])
        top_left_corner = OperatorTj.__cross(mtx, [0, source.text_rise + source.font_size, 1])
        # fmt: on

        # determine x,y, width, height
        # (assumes horizontal, non-rotated writing)
        # fmt: off
        x = round(min([bottom_left_corner[0], bottom_right_corner[0]]))
        y = round(min([bottom_left_corner[1], bottom_right_corner[1]]))
        user_space_width: int = round(abs(bottom_left_corner[0] - bottom_right_corner[0]))
        user_space_height = round(abs(top_left_corner[1] - bottom_right_corner[1]))
        # fmt: on

        # calculate effective font size
        effective_font_size: float = (mtx[0][1] ** 2 + mtx[1][1] ** 2) ** 0.5

        # Trigger event
        source.text(
            fill_color=source.non_stroke_color,
            font_size=effective_font_size,
            font=source.font,
            height=user_space_height,
            s=text_being_rendered,
            stroke_color=source.stroke_color,
            text_rendering_mode=source.text_rendering_mode,
            width=user_space_width,
            x=x,
            y=y,
        )

        # Update text rendering location
        # This code only takes into account the text-matrix
        source.text_matrix[2][0] += user_space_width

    def get_name(self) -> str:
        """Return the operator token 'Tj'."""
        return "Tj"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

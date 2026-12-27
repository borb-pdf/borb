#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'q' PDF operator.

The graphics state is restored by Q.
"""

from __future__ import annotations

import typing

from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class Operatorq(Operator):
    """Handler for the 'q' PDF operator.

    Save the tracked graphics state on the stack.
    """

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
        """Save the tracked graphics state on the stack."""
        import copy

        source.graphics_state_stack += [
            {
                "character_spacing": source.character_spacing,
                "color_rendering_intent": source.color_rendering_intent,
                "dash_array": copy.deepcopy(source.dash_array),
                "dash_phase": source.dash_phase,
                "font": source.font,
                "font_size": source.font_size,
                "horizontal_scaling": source.horizontal_scaling,
                "word_spacing": source.word_spacing,
                "text_rise": source.text_rise,
                "text_rendering_mode": source.text_rendering_mode,
                "flatness_tolerance": source.flatness_tolerance,
                "leading": source.leading,
                "line_cap_style": source.line_cap_style,
                "line_join_style": source.line_join_style,
                "line_width": source.line_width,
                "miter_limit": source.miter_limit,
                "non_stroke_color": source.non_stroke_color,
                "non_stroke_color_space": source.non_stroke_color_space,
                "stroke_color": source.stroke_color,
                "stroke_color_space": source.stroke_color_space,
                "text_line_matrix": copy.deepcopy(source.text_line_matrix),
                "text_matrix": copy.deepcopy(source.text_matrix),
                "transformation_matrix": copy.deepcopy(source.transformation_matrix),
            }
        ]
        pass

    def get_name(self) -> str:
        """Return the operator token 'q'."""
        return "q"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

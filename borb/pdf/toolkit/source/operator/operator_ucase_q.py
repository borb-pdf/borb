#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'Q' PDF operator.

The saved graphics state is pushed by q.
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


class OperatorQ(Operator):
    """Handler for the 'Q' PDF operator.

    Restore the most recently saved graphics state.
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
        """Restore the most recently saved graphics state."""
        # fmt: off
        graphics_state = source.graphics_state_stack[-1]
        source.graphics_state_stack.pop(-1)
        source.character_spacing = graphics_state["character_spacing"]
        source.color_rendering_intent = graphics_state["color_rendering_intent"]
        source.dash_array = graphics_state["dash_array"]
        source.dash_phase = graphics_state["dash_phase"]
        source.font = graphics_state["font"]
        source.font_size = graphics_state["font_size"]
        source.horizontal_scaling = graphics_state["horizontal_scaling"]
        source.word_spacing = graphics_state["word_spacing"]
        source.text_rise = graphics_state["text_rise"]
        source.text_rendering_mode = graphics_state["text_rendering_mode"]
        source.flatness_tolerance = graphics_state["flatness_tolerance"]
        source.leading = graphics_state["leading"]
        source.line_cap_style = graphics_state["line_cap_style"]
        source.line_join_style = graphics_state["line_join_style"]
        source.line_width = graphics_state["line_width"]
        source.miter_limit = graphics_state["miter_limit"]
        source.non_stroke_color = graphics_state["non_stroke_color"]
        source.non_stroke_color_space = graphics_state["non_stroke_color_space"]
        source.stroke_color = graphics_state["stroke_color"]
        source.stroke_color_space = graphics_state["stroke_color_space"]
        source.text_line_matrix = graphics_state["text_line_matrix"]
        source.text_matrix = graphics_state["text_matrix"]
        source.transformation_matrix = graphics_state["transformation_matrix"]
        pass
        # fmt: on

    def get_name(self) -> str:
        """Return the operator token 'Q'."""
        return "Q"

    def get_number_of_operands(self) -> int:
        """Return 0; this operator takes zero operands."""
        return 0

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Filter text events by approximate font color."""

from __future__ import annotations

import typing

from borb.pdf.color.x11_color import X11Color
from borb.pdf.toolkit.pipe import Pipe
from borb.pdf.toolkit.source.event.text_event import TextEvent

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.color.rgb_color import RGBColor
    from borb.pdf.toolkit.event import Event


class ByFontColor(Pipe):
    """Filter text events by approximate font color."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, font_color: Color):
        """Set the target font color.

        :param font_color: The font color to filter for. Text elements rendered
            using this font color will be processed by this filter.
        """
        super().__init__()
        self.__font_color: Color = font_color

    #
    # PRIVATE
    #

    @staticmethod
    def __dist(c0: Color, c1: Color) -> float:
        r0: RGBColor = c0.to_rgb_color()
        r1: RGBColor = c1.to_rgb_color()
        delta: float = (r0.get_red() - r1.get_red()) ** 2
        delta += (r0.get_green() - r1.get_green()) ** 2
        delta += (r0.get_blue() - r1.get_blue()) ** 2
        delta = delta**0.5
        return delta

    #
    # PUBLIC
    #
    def process(self, event: Event) -> None:
        """Forward text events whose effective font color is close to the target.

        Accept an RGB distance up to 5% of the distance from black to white.
        """
        if not isinstance(event, TextEvent):
            return
        font_color: typing.Optional[Color] = event.get_font_color()
        if font_color is None:
            return

        # IF the font_color does not match
        # THEN return
        # fmt: off
        normalized_color_distance: float = ByFontColor.__dist(self.__font_color, font_color) / ByFontColor.__dist(X11Color.BLACK, X11Color.WHITE)
        if normalized_color_distance > 0.05:
            return
        # fmt: on

        # IF there is no next Pipe
        # THEN return
        next_pipe: typing.Optional[Pipe] = self.get_next()
        if next_pipe is None:
            return

        # pass along to the next Pipe
        next_pipe.process(event)

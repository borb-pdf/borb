#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define events for text in page content."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.event import Event

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.font.font import Font
    from borb.pdf.page import Page


class TextEvent(Event):
    """Text, appearance, and location emitted while interpreting a PDF page."""

    #
    # CONSTRUCTOR
    #
    def __init__(
        self,
        fill_color: Color,
        font_size: float,
        font: Font,
        glyph_positions: typing.List[typing.Tuple[float, float]],
        height: float,
        page: Page,
        s: str,
        stroke_color: Color,
        text_rendering_mode: int,
        width: float,
        x: float,
        y: float,
    ):
        """Store the text, font, rendering mode, colors, and bounds.

        :param fill_color: The fill color used to render the text.
        :param font_size: The size of the font.
        :param font: The font used to render the text.
        :param glyph_positions: Page-space origins of the decoded characters.
        :param height: The height of the text bounding box in user space.
        :param page: The page on which the text is rendered.
        :param s: The text string to be rendered.
        :param stroke_color: The stroke color used to render the text.
        :param text_rendering_mode: The text rendering mode.
        :param width: The width of the text bounding box in user space.
        :param x: The horizontal position of the text in user space.
        :param y: The vertical position of the text in user space.
        """
        super().__init__()
        self.__fill_color: Color = fill_color
        self.__font_size: float = font_size
        self.__font: Font = font
        self.__height: float = height
        self.__page: Page = page
        self.__s: str = s
        self.__stroke_color: Color = stroke_color
        self.__text_rendering_mode: int = text_rendering_mode
        self.__width: float = width
        self.__x: float = x
        self.__y: float = y
        self.__glyph_positions: typing.List[typing.Tuple[float, float]] = (
            glyph_positions
        )

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_fill_color(self) -> Color:
        """Return the text fill color."""
        return self.__fill_color

    def get_font(self) -> Font:
        """Return the font associated with this text."""
        return self.__font

    def get_font_color(self) -> typing.Optional[Color]:
        """Return the fill or stroke color selected by the rendering mode.

        Use the fill color when both are applied. Return None if neither is applied.
        """
        if self.__text_rendering_mode in (0, 4):
            return self.__fill_color
        if self.__text_rendering_mode in (1, 5):
            return self.__stroke_color
        if self.__text_rendering_mode in (2, 6):
            return self.__fill_color
        return None

    def get_font_size(self) -> float:
        """Return the effective font size in points."""
        return self.__font_size

    def get_glyph_positions(self) -> typing.List[typing.Tuple[float, float]]:
        """Return the page-space origin of each decoded character."""
        return self.__glyph_positions

    def get_height(self) -> float:
        """Return the height of the text bounds in user space."""
        return self.__height

    def get_page(self) -> Page:
        """Return the page associated with the text event."""
        return self.__page

    def get_stroke_color(self) -> Color:
        """Return the text stroke color."""
        return self.__stroke_color

    def get_text(self) -> str:
        """Return the decoded text."""
        return self.__s

    def get_width(self) -> float:
        """Return the width of the text bounds in user space."""
        return self.__width

    def get_x(self) -> float:
        """Return the horizontal text position in user space."""
        return self.__x

    def get_y(self) -> float:
        """Return the vertical text position in user space."""
        return self.__y

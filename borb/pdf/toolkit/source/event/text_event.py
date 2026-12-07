#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Event triggered when text is placed on a page.

This event represents the action of rendering a text string on a PDF page. It captures
essential details about the text, including its position, font, font size, font color,
and the content itself. This allows the event to be processed, analyzed, or modified by
components in the PDF processing pipeline.
"""

import typing

from borb.pdf.color.color import Color
from borb.pdf.font.font import Font
from borb.pdf.page import Page
from borb.pdf.toolkit.event import Event


class TextEvent(Event):
    """
    Event triggered when text is placed on a page.

    This event represents the action of rendering a text string on a PDF page. It captures
    essential details about the text, including its position, font, font size, font color,
    and the content itself. This allows the event to be processed, analyzed, or modified by
    components in the PDF processing pipeline.
    """

    #
    # CONSTRUCTOR
    #
    def __init__(
        self,
        fill_color: Color,
        font_size: float,
        font: Font,
        height: float,
        page: Page,
        s: str,
        stroke_color: Color,
        text_rendering_mode: int,
        width: float,
        x: float,
        y: float,
    ):
        """
        Initialize a new instance of the TextEvent class.

        This constructor creates a text event containing the information required to
        render a text string on a specific PDF page, including its content, appearance,
        position, and dimensions.

        :param fill_color:          The fill color used to render the text.
        :param font_size:           The size of the font.
        :param font:                The font used to render the text.
        :param height:              The height of the text bounding box in user space.
        :param page:                The page on which the text is rendered.
        :param s:                   The text string to be rendered.
        :param stroke_color:        The stroke color used to render the text.
        :param text_rendering_mode: The text rendering mode.
        :param width:               The width of the text bounding box in user space.
        :param x:                   The horizontal position of the text in user space.
        :param y:                   The vertical position of the text in user space.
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

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_fill_color(self) -> Color:
        """
        Get the fill color used to render the text.

        :return: The text fill color.
        """
        return self.__fill_color

    def get_font(self) -> Font:
        """
        Retrieve the font used for the text event.

        :return: The `Font` object representing the typeface used in the text event.
        """
        return self.__font

    def get_font_color(self) -> typing.Optional[Color]:
        """
        Retrieve the effective font color used for the text event.

        The returned color depends on the text rendering mode. When the text
        is both filled and stroked, the fill color takes precedence.

        :return: The effective font color, or None if the text is invisible.
        """
        if self.__text_rendering_mode in (0, 4):
            return self.__fill_color
        if self.__text_rendering_mode in (1, 5):
            return self.__stroke_color
        if self.__text_rendering_mode in (2, 6):
            return self.__fill_color
        return None

    def get_font_size(self) -> float:
        """
        Retrieve the font size used for the text event.

        :return: A float representing the size of the font in points.
        """
        return self.__font_size

    def get_height(self) -> float:
        """
        Return the height of the text.

        :return: The height of the text.
        """
        return self.__height

    def get_page(self) -> Page:
        """
        Return the page where the text is placed.

        :return: The page in the document where the text appears.
        """
        return self.__page

    def get_stroke_color(self) -> Color:
        """
        Get the stroke color used to render the text.

        :return: The text stroke color.
        """
        return self.__stroke_color

    def get_text(self) -> str:
        """
        Retrieve the text content of the text event.

        :return: A string containing the text for the event.
        """
        return self.__s

    def get_width(self) -> float:
        """
        Return the width of the text.

        :return: The width of the text.
        """
        return self.__width

    def get_x(self) -> float:
        """
        Retrieve the x-coordinate of the text event.

        :return: A float representing the x-coordinate of the text's position.
        """
        return self.__x

    def get_y(self) -> float:
        """
        Retrieve the y-coordinate of the text event.

        :return: A float representing the y-coordinate of the text's position.
        """
        return self.__y

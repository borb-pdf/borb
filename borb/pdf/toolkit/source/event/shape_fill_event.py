#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define events for filled paths in page content."""

from __future__ import annotations

from borb.pdf.toolkit.event import Event

import typing

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.page import Page
    from borb.pdf.toolkit.source.operator.source import ShapeType


class ShapeFillEvent(Event):
    """Path, fill color, and winding rule for a fill operation."""

    #
    # CONSTRUCTOR
    #
    def __init__(
        self,
        fill_color: Color,
        page: Page,
        shape: ShapeType,
        use_even_odd_rule: bool,
    ):
        """Store the filled path, fill color, and winding rule.

        :param fill_color: The color used to fill the shape.
        :param page: The page on which the shape is being filled.
        :param shape: The shape being filled.
        :param use_even_odd_rule: Flag indicating whether the even-odd rule is used
            for filling the shape.
        """
        super().__init__()
        self.__fill_color: Color = fill_color
        self.__page: Page = page
        self.__shape: ShapeType = shape
        self.__use_even_odd_rule: bool = use_even_odd_rule

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_fill_color(self) -> Color:
        """Return the fill color."""
        return self.__fill_color

    def get_height(self) -> float:
        """Return the height of the shape bounding box."""
        return (
            max([max(line[0][1], line[1][1]) for line in self.__shape]) - self.get_y()
        )

    def get_page(self) -> Page:
        """Return the page associated with the fill event."""
        return self.__page

    def get_shape(self) -> ShapeType:
        """Return the filled shape."""
        return self.__shape

    def get_use_even_odd_rule(self) -> bool:
        """Return whether the fill uses the even-odd rule."""
        return self.__use_even_odd_rule

    def get_width(self) -> float:
        """Return the width of the shape bounding box."""
        return (
            max([max(line[0][0], line[1][0]) for line in self.__shape]) - self.get_x()
        )

    def get_x(self) -> float:
        """Return the minimum x-coordinate of the shape bounding box."""
        return min([min(line[0][0], line[1][0]) for line in self.__shape])

    def get_y(self) -> float:
        """Return the minimum y-coordinate of the shape bounding box."""
        return min([min(line[0][1], line[1][1]) for line in self.__shape])

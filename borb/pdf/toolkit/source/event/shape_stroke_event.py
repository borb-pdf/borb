#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define events for stroked paths in page content."""

from __future__ import annotations

from borb.pdf.toolkit.event import Event

import typing

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.page import Page
    from borb.pdf.toolkit.source.operator.source import ShapeType


class ShapeStrokeEvent(Event):
    """Path, stroke color, and line width for a stroke operation."""

    #
    # CONSTRUCTOR
    #
    def __init__(
        self,
        line_width: float,
        page: Page,
        shape: ShapeType,
        stroke_color: Color,
    ):
        """Store the stroked path, stroke color, and line width.

        :param line_width: The width of the line used for stroking the shape.
            Determines the thickness of the stroke outline.
        :param page: The specific page of the document where the shape is stroked.
            Defines the placement context for the event.
        :param shape: The shape to be stroked. Represents the geometric outline or
            path being rendered with a stroke.
        :param stroke_color: The color used for stroking the shape. Defines the
            visual appearance of the stroke.
        """
        super().__init__()
        self.__line_width: float = line_width
        self.__page: Page = page
        self.__shape: ShapeType = shape
        self.__stroke_color: Color = stroke_color

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_height(self) -> float:
        """Return the height of the shape bounding box."""
        return (
            max([max(line[0][1], line[1][1]) for line in self.__shape]) - self.get_y()
        )

    def get_page(self) -> Page:
        """Return the page associated with the stroke event."""
        return self.__page

    def get_shape(self) -> ShapeType:
        """Return the stroked shape."""
        return self.__shape

    def get_stroke_color(self) -> Color:
        """Return the stroke color."""
        return self.__stroke_color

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

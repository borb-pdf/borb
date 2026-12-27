#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Filter positioned events against page bounds."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.pipe import Pipe

if typing.TYPE_CHECKING:
    from borb.pdf.toolkit.event import Event


class Inside(Pipe):
    """Filter positioned events against page bounds."""

    #
    # CONSTRUCTOR
    #
    def __init__(self, x: int, y: int, width: int, height: int):
        """Set the bounds used to filter page events.

        :param x: The x-coordinate of the lower-left corner of the rectangular area.
        :param y: The y-coordinate of the lower-left corner of the rectangular area.
        :param width: The width of the rectangular area.
        :param height: The height of the rectangular area.
        """
        super().__init__()
        self.__x: int = x
        self.__y: int = y
        self.__width: int = width
        self.__height: int = height

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def process(self, event: Event) -> None:
        """Forward events that fit within the vertical bounds and the right edge.

        The left edge is not currently enforced.
        """
        # IF there is no next Pipe
        # THEN return
        next_pipe: typing.Optional[Pipe] = self.get_next()
        if next_pipe is None:
            return

        # IF the event is within the specified bounds
        # THEN pass the event
        from borb.pdf.toolkit.source.event.shape_fill_event import ShapeFillEvent
        from borb.pdf.toolkit.source.event.shape_stroke_event import ShapeStrokeEvent
        from borb.pdf.toolkit.source.event.image_event import ImageEvent
        from borb.pdf.toolkit.source.event.text_event import TextEvent

        if (
            isinstance(event, ShapeFillEvent)
            or isinstance(event, ShapeStrokeEvent)
            or isinstance(event, ImageEvent)
            or isinstance(event, TextEvent)
        ) and (
            (event.get_y() >= self.__y)
            and (event.get_y() + event.get_height() <= self.__y + self.__height)
            and (event.get_x() >= event.get_x())
            and (event.get_x() + event.get_width() <= self.__x + self.__width)
        ):
            next_pipe.process(event)

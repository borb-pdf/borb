#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Draw bounding boxes around selected text events."""

from __future__ import annotations

import typing

from borb.pdf.color.x11_color import X11Color
from borb.pdf.layout_element.shape.shape import Shape
from borb.pdf.toolkit.sink.sink import Sink
from borb.pdf.toolkit.source.event.text_event import TextEvent

if typing.TYPE_CHECKING:
    from borb.pdf.toolkit.event import Event


class DrawBoundingBoxes(Sink):
    """Draw bounding boxes around selected text events."""

    #
    # CONSTRUCTOR
    #
    def __init__(self, text_event_indices_to_mark: typing.List[int] = []):
        """Set the indices of nonblank text events to mark."""
        super().__init__()
        self.__count: int = -1
        self.__event_indices_to_mark: typing.List[int] = text_event_indices_to_mark

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def process(self, event: Event) -> None:
        """Draw a red box around selected nonblank text events on the event page.

        Indices are zero-based and count only nonblank text events.
        """
        if not isinstance(event, TextEvent):
            return

        if len(event.get_text().strip()) == 0:
            return

        self.__count += 1

        # render
        if self.__count in self.__event_indices_to_mark:
            Shape(
                coordinates=[
                    (0, 0),
                    (0, event.get_height()),
                    (event.get_width(), event.get_height()),
                    (event.get_width(), 0),
                    (0, 0),
                ],
                stroke_color=X11Color.RED,
            ).paint(
                available_space=(
                    int(event.get_x()),
                    int(event.get_y()),
                    int(event.get_width()),
                    int(event.get_height()),
                ),
                page=event.get_page(),
            )

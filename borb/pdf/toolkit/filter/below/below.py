#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Filter events by a maximum y-coordinate."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.pipe import Pipe
from borb.pdf.toolkit.source.event.image_event import ImageEvent
from borb.pdf.toolkit.source.event.shape_fill_event import ShapeFillEvent
from borb.pdf.toolkit.source.event.shape_stroke_event import ShapeStrokeEvent
from borb.pdf.toolkit.source.event.text_event import TextEvent

if typing.TYPE_CHECKING:
    from borb.pdf.toolkit.event import Event


class Below(Pipe):
    """Filter events by a maximum y-coordinate."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, y: int):
        """Set the maximum y-coordinate for positioned events.

        :param y: The y-coordinate threshold for filtering. Only elements located
            below this value will be processed.
        """
        super().__init__()
        self.__y: int = y

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def process(
        self,
        event: Event,
    ):
        """Forward positioned events whose y-coordinate is at or below the threshold."""
        # IF there is no next Pipe
        # THEN return
        next_pipe: typing.Optional[Pipe] = self.get_next()
        if next_pipe is None:
            return

        # pass along to the next Pipe
        if (
            isinstance(event, ShapeFillEvent)
            or isinstance(event, ShapeStrokeEvent)
            or isinstance(event, ImageEvent)
            or isinstance(event, TextEvent)
        ) and event.get_y() <= self.__y:
            next_pipe.process(event)

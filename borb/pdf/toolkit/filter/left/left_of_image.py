#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Buffer events for a left-of-image filter."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.pipe import Pipe
from borb.pdf.toolkit.source.event.end_page_event import EndPageEvent
from borb.pdf.toolkit.source.event.image_event import ImageEvent
from borb.pdf.toolkit.source.event.shape_fill_event import ShapeFillEvent
from borb.pdf.toolkit.source.event.shape_stroke_event import ShapeStrokeEvent
from borb.pdf.toolkit.source.event.text_event import TextEvent

if typing.TYPE_CHECKING:
    from borb.pdf.toolkit.event import Event


class LeftOfImage(Pipe):
    """Buffer events for a left-of-image filter."""

    #
    # CONSTRUCTOR
    #

    def __init__(self):
        """Initialize the per-page event buffer."""
        super().__init__()
        self.__events_per_page: typing.Dict[int, typing.List[Event]] = {}  # type: ignore[annotation-unchecked]

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def process(self, event: Event) -> None:
        """Buffer events and forward only unpositioned events when a page with images ends.

        Filtering positioned events against the image bounds is not implemented.
        """
        self.__events_per_page[event.get_page_nr()] = self.__events_per_page.get(
            event.get_page_nr(), []
        ) + [event]

        # IF there is no next Pipe
        # THEN return
        next_pipe: typing.Optional[Pipe] = self.get_next()
        if next_pipe is None:
            return

        # EndPageEvent
        if isinstance(event, EndPageEvent):
            bounding_boxes: typing.List[typing.Tuple[int, int, int, int]] = [
                (0, int(x.get_y()), int(x.get_x()), int(x.get_height()))
                for x in self.__events_per_page[event.get_page_nr()]
                if isinstance(x, ImageEvent)
            ]
            if len(bounding_boxes) == 0:
                return

            for event_in_page in self.__events_per_page[event.get_page_nr()]:
                # pass along to the next Pipe
                if (
                    isinstance(event_in_page, ShapeFillEvent)
                    or isinstance(event_in_page, ShapeStrokeEvent)
                    or isinstance(event_in_page, ImageEvent)
                    or isinstance(event_in_page, TextEvent)
                ):
                    # TODO
                    pass
                else:
                    next_pipe.process(event_in_page)

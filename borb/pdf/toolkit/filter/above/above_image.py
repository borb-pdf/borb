#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Filter each page using the lowest image top edge."""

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


class AboveImage(Pipe):
    """Filter each page using the lowest image top edge."""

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
        """Buffer events until the page ends, then forward those above the image threshold.

        Use the lowest image top edge, or the page height if there are no images.
        Forward unpositioned events without applying the threshold.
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
            y_limit: float = min(
                [
                    x.get_y() + x.get_height()
                    for x in self.__events_per_page[event.get_page_nr()]
                    if isinstance(x, ImageEvent)
                ]
                + [event.get_page().get_size()[1]]
            )

            for event_in_page in self.__events_per_page[event.get_page_nr()]:
                # pass along to the next Pipe
                if (
                    isinstance(event_in_page, ShapeFillEvent)
                    or isinstance(event_in_page, ShapeStrokeEvent)
                    or isinstance(event_in_page, ImageEvent)
                    or isinstance(event_in_page, TextEvent)
                ):
                    if event_in_page.get_y() >= y_limit:
                        next_pipe.process(event_in_page)
                else:
                    next_pipe.process(event_in_page)

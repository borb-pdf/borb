#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Filter text events by font name."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.pipe import Pipe
from borb.pdf.toolkit.source.event.text_event import TextEvent

if typing.TYPE_CHECKING:
    from borb.pdf.toolkit.event import Event


class ByFont(Pipe):
    """Filter text events by font name."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, font_name: str):
        """Set the required font name.

        :param font_name: The name of the font to filter for. Text elements rendered
            using this font will be processed by this filter.
        """
        super().__init__()
        self.__font_name: str = font_name

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #
    def process(self, event: Event) -> None:
        """Forward text events whose font dictionary has the requested Name entry."""
        if not isinstance(event, TextEvent):
            return

        # IF the font_name does not match
        # THEN return
        font_name: typing.Optional[str] = event.get_font().get("Name", None)
        if font_name != self.__font_name:
            return

        # IF there is no next Pipe
        # THEN return
        next_pipe: typing.Optional[Pipe] = self.get_next()
        if next_pipe is None:
            return

        # pass along to the next Pipe
        next_pipe.process(event)

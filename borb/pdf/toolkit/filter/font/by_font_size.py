#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Filter text events by a font-size range."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.pipe import Pipe
from borb.pdf.toolkit.source.event.text_event import TextEvent

if typing.TYPE_CHECKING:
    from borb.pdf.toolkit.event import Event


class ByFontSize(Pipe):
    """Filter text events by a font-size range."""

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        max_font_size: typing.Optional[int] = None,
        min_font_size: typing.Optional[int] = None,
    ):
        """Set the inclusive range of accepted font sizes.

        :param max_font_size: The maximum font size to filter for. Defaults to the
            largest possible integer if not specified.
        :param min_font_size: The minimum font size to filter for. Defaults to 0 if
            not specified.
        """
        super().__init__()
        self.__max_font_size: int = max_font_size or (2**32)
        self.__min_font_size: int = min_font_size or 0

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #
    def process(self, event: Event) -> None:
        """Forward text events whose font size falls within the inclusive range."""
        if not isinstance(event, TextEvent):
            return

        # IF the font_color does not match
        # THEN return
        if event.get_font_size() < self.__min_font_size:
            return
        if event.get_font_size() > self.__max_font_size:
            return

        # IF there is no next Pipe
        # THEN return
        next_pipe: typing.Optional[Pipe] = self.get_next()
        if next_pipe is None:
            return

        # pass along to the next Pipe
        next_pipe.process(event)

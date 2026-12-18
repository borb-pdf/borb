#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Filter events by odd zero-based page index."""

import typing

from borb.pdf.toolkit.event import Event
from borb.pdf.toolkit.pipe import Pipe


class OddPages(Pipe):
    """Filter events by odd zero-based page index."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def process(self, event: Event) -> None:
        """Forward events from zero-based odd page indices."""
        # IF there is no next Pipe
        # THEN return
        next_pipe: typing.Optional[Pipe] = self.get_next()
        if next_pipe is None:
            return

        # push to next pipe
        page_nr: int = event.get_page_nr()
        if (page_nr != -1) and (page_nr % 2 == 1):
            next_pipe.process(event)

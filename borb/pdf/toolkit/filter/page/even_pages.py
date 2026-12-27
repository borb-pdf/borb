#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Filter events by even zero-based page index."""

from __future__ import annotations

import typing

from borb.pdf.toolkit.pipe import Pipe

if typing.TYPE_CHECKING:
    from borb.pdf.toolkit.event import Event


class EvenPages(Pipe):
    """Filter events by even zero-based page index."""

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
        """Forward events from zero-based even page indices, including index zero."""
        # IF there is no next Pipe
        # THEN return
        next_pipe: typing.Optional[Pipe] = self.get_next()
        if next_pipe is None:
            return

        # push to next pipe
        page_nr: int = event.get_page_nr()
        if (page_nr != -1) and (page_nr % 2 == 0):
            next_pipe.process(event)

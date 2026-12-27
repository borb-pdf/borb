#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define the event emitted after the pipeline processes a page."""

from __future__ import annotations

from borb.pdf.toolkit.event import Event

import typing

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page


class EndPageEvent(Event):
    """Event marking the end of page processing."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, page: Page):
        """Store the page that finished processing.

        :param page: The page that has finished rendering.
        """
        super().__init__()
        self.__page: Page = page

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_page(self) -> Page:
        """Return the page that finished processing."""
        return self.__page

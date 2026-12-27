#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define the base component of an event pipeline."""

from __future__ import annotations

import typing

if typing.TYPE_CHECKING:
    from borb.pdf.toolkit.event import Event


class Pipe:
    """Base class for linked event-processing components."""

    #
    # CONSTRUCTOR
    #

    def __init__(self):
        """Initialize a pipe without a downstream component."""
        self.__next: typing.Optional[Pipe] = None  # type: ignore[annotation-unchecked]

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_next(self) -> typing.Optional[Pipe]:
        """Return the downstream pipe, or None if no pipe is configured."""
        return self.__next

    def process(self, event: Event) -> None:
        """Accept an event without processing or forwarding it.

        Override this method to handle events in a concrete pipe.
        """
        pass

    def set_next(self, pipe: Pipe) -> Pipe:
        """Set the downstream pipe and return this pipe."""
        self.__next = pipe
        return self

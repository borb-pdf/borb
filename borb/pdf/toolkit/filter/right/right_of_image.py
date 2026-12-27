#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Placeholder for filtering content to the right of images."""

from __future__ import annotations

from borb.pdf.toolkit.pipe import Pipe

import typing

if typing.TYPE_CHECKING:
    from borb.pdf.toolkit.event import Event


class RightOfImage(Pipe):
    """Placeholder for filtering content to the right of images."""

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
        """Accept the event without forwarding it."""
        pass

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Base class for sinks that collect pipeline output."""

import typing

from borb.pdf.toolkit.pipe import Pipe


class Sink(Pipe):
    """Base class for sinks that collect pipeline output."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_output(self) -> typing.Any:
        """Return the result accumulated by this sink.

        The base implementation returns None.
        """
        return None

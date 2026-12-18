#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Represent grayscale colors and convert them to RGB."""

from borb.pdf.color.color import Color
from borb.pdf.color.rgb_color import RGBColor


class GrayscaleColor(Color):
    """Store an intensity from zero (black) to one (white)."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, level: float):
        """
        Initialize a GrayscaleColor object with a specified intensity level.

        The `GrayscaleColor` class represents a color in grayscale,
        where the intensity level is a float between 0 and 1.
        A level of 0 corresponds to black, and a level of 1 corresponds to white.

        :param level: The intensity level of the grayscale color, must be between 0 (black) and 1 (white).
        """
        super().__init__()
        # fmt: off
        assert 0 <= level <= 1, f"Grayscale intensity level out of range: {level}. Must be between 0 and 1."
        # fmt: on
        self.__level: float = level

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_level(self) -> float:
        """Return the grayscale intensity from zero to one."""
        return self.__level

    def to_rgb_color(self) -> RGBColor:
        """Return a new RGB color with three equal channels."""
        return RGBColor(
            red=int(self.__level * 255),
            green=int(self.__level * 255),
            blue=int(self.__level * 255),
        )

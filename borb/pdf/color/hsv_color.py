#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Represent HSV colors and convert them to RGB."""

import math

from borb.pdf.color.color import Color
from borb.pdf.color.rgb_color import RGBColor


class HSVColor(Color):
    """Store hue in degrees and saturation and value as fractions."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, hue: float, saturation: float, value: float):
        """
        Initialize an HSVColor object with the given hue, saturation, and value components.

        The `HSVColor` class represents a color in the HSV (Hue, Saturation, Value) color model.
        This constructor initializes the color using the specified hue, saturation, and value, where:
        - `hue` represents the color's angle on the color wheel (0 to 360 degrees).
        - `saturation` defines the intensity of the color (0 for grayscale to 1 for full color).
        - `value` indicates the brightness of the color (0 for black to 1 for full brightness).

        :param hue: The hue of the color, in degrees (0 <= hue <= 360).
        :param saturation: The saturation level of the color (0 <= saturation <= 1).
        :param value: The brightness level of the color (0 <= value <= 1).
        """
        super().__init__()
        # fmt: off
        assert 0 <= hue <= 360, f"'hue' must be between 0 and 360, inclusive (got {hue})."
        assert 0 <= saturation <= 1, f"'saturation' must be between 0 and 1, inclusive (got {saturation})."
        assert 0 <= value <= 1, f"'value' must be between 0 and 1, inclusive (got {value})."
        # fmt: on
        self.__hue: float = hue
        self.__saturation: float = saturation
        self.__value: float = value

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_hue(self) -> float:
        """Return the hue component of the HSV color.

        This method returns the hue component as a float in the range [0, 360].

        :return: The hue component of this HSVColor, as a float between 0 and 360.
        """
        return self.__hue

    def get_saturation(self) -> float:
        """Return the saturation component of the HSV color.

        This method returns the saturation component as a float in the range [0, 1].

        :return: The saturation component of this HSVColor, as a float between 0 and 1.
        """
        return self.__saturation

    def get_value(self) -> float:
        """Return the value component of the HSV color.

        This method returns the value component as a float in the range [0, 1].

        :return: The value component of this HSVColor, as a float between 0 and 1.
        """
        return self.__value

    def to_rgb_color(self) -> RGBColor:
        """Convert the HSV components to a new RGB color."""
        # Normalize hue to the range [0, 360)
        self.__hue %= 360

        if self.__saturation == 0:
            # Grayscale color (no saturation means R = G = B = Value)
            gray = round(self.__value * 255)
            return RGBColor(red=gray, green=gray, blue=gray)

        hi = math.floor(self.__hue / 60) % 6
        f = (self.__hue / 60) - hi
        p = self.__value * (1.0 - self.__saturation)
        q = self.__value * (1.0 - f * self.__saturation)
        t = self.__value * (1.0 - (1.0 - f) * self.__saturation)

        # Map HSV to RGB based on the region (hi)
        if hi == 0:
            r, g, b = self.__value, t, p
        elif hi == 1:
            r, g, b = q, self.__value, p
        elif hi == 2:
            r, g, b = p, self.__value, t
        elif hi == 3:
            r, g, b = p, q, self.__value
        elif hi == 4:
            r, g, b = t, p, self.__value
        elif hi == 5:
            r, g, b = self.__value, p, q
        else:
            raise ValueError("Could not convert the hue from HSV to RGB.")

        # Convert to integer RGB values using rounding
        return RGBColor(red=round(r * 255), green=round(g * 255), blue=round(b * 255))

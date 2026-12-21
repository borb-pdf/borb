#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Convert hexadecimal RGB notation to color components."""

from borb.pdf.color.rgb_color import RGBColor


class HexColor(RGBColor):
    """Represent an RGB color initialized from hexadecimal notation."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, hex: str):
        """Initialize an RGB color from a short or full hexadecimal code.

        :param hex: Three or six hexadecimal digits, optionally prefixed with #.
        :raises AssertionError: If the length or digits are invalid.
        """
        # trim leading # if needed
        if hex.startswith("#"):
            hex = hex[1:]

        # convert to uppercase
        hex = hex.upper()

        # shorthand css
        if len(hex) == 3:
            hex = "".join([char * 2 for char in hex])

        # fmt: off
        assert len(hex) == 6, "A hex color must have 3 or 6 digits, with an optional leading '#'."
        assert all([c in "0123456789ABCDEF" for c in hex]), "A hex color must contain only hexadecimal digits (0–9, A–F)."
        # fmt: on

        # call to super
        r, g, b = int(hex[0:2], 16), int(hex[2:4], 16), int(hex[4:6], 16)
        super().__init__(red=r, green=g, blue=b)

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

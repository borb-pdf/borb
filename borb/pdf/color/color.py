#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define the common color type and RGB mixing helpers."""

from __future__ import annotations

import typing

if typing.TYPE_CHECKING:
    from borb.pdf.color.rgb_color import RGBColor


class Color(dict):
    """Represent a color that can be converted to RGB by a subclass."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def darker(self) -> Color:
        """Return a new RGB color by mixing this color with 5% black."""
        from borb.pdf.color.rgb_color import RGBColor

        c1: RGBColor = self.to_rgb_color()
        c2: RGBColor = RGBColor(0, 0, 0)
        alpha: float = 0.05
        r: int = min(int(c1.get_red() * (1.0 - alpha) + c2.get_red() * alpha), 255)
        g: int = min(int(c1.get_green() * (1.0 - alpha) + c2.get_green() * alpha), 255)
        b: int = min(int(c1.get_blue() * (1.0 - alpha) + c2.get_blue() * alpha), 255)
        return RGBColor(r, g, b)

    def lighter(self) -> Color:
        """Return a new RGB color by mixing this color with 5% white."""
        from borb.pdf.color.rgb_color import RGBColor

        c1: RGBColor = self.to_rgb_color()
        c2: RGBColor = RGBColor(255, 255, 255)
        alpha: float = 0.05
        r: int = min(int(c1.get_red() * (1.0 - alpha) + c2.get_red() * alpha), 255)
        g: int = min(int(c1.get_green() * (1.0 - alpha) + c2.get_green() * alpha), 255)
        b: int = min(int(c1.get_blue() * (1.0 - alpha) + c2.get_blue() * alpha), 255)
        return RGBColor(r, g, b)

    def to_rgb_color(self) -> RGBColor:
        """Return None in the base class; subclasses provide RGB conversion."""
        return None  # type: ignore[return-value]

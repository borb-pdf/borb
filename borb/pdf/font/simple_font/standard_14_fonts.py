#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Look up the standard PDF font families and variants."""

from __future__ import annotations

import typing

from borb.pdf.font.simple_font.courier.courier import Courier
from borb.pdf.font.simple_font.courier.courier_bold import CourierBold
from borb.pdf.font.simple_font.courier.courier_bold_italic import CourierBoldItalic
from borb.pdf.font.simple_font.courier.courier_italic import CourierItalic
from borb.pdf.font.simple_font.helvetica.helvetica import Helvetica
from borb.pdf.font.simple_font.helvetica.helvetica_bold import HelveticaBold
from borb.pdf.font.simple_font.helvetica.helvetica_bold_italic import (
    HelveticaBoldItalic,
)
from borb.pdf.font.simple_font.helvetica.helvetica_italic import HelveticaItalic
from borb.pdf.font.simple_font.symbol.symbol import Symbol
from borb.pdf.font.simple_font.times.times import Times
from borb.pdf.font.simple_font.times.times_bold import TimesBold
from borb.pdf.font.simple_font.times.times_bold_italic import TimesBoldItalic
from borb.pdf.font.simple_font.times.times_italic import TimesItalic
from borb.pdf.font.simple_font.zapfdingbats.zapfdingbats import ZapfDingbats

if typing.TYPE_CHECKING:
    from borb.pdf.font.font import Font


class Standard14Fonts:
    """Provide factory lookup for the 14 standard PDF fonts."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    @staticmethod
    def get(name: str) -> typing.Optional[Font]:
        """Look up a standard PDF font using case-insensitive name matching.

        Recognize family and style fragments in the supplied name. Return a
        new font instance, or None if no family matches.
        """
        s0: str = name.upper()

        # COURIER
        if "COURIER" in s0:
            if ("BOLD" in s0) and ("ITALIC" in s0):
                return CourierBoldItalic()
            if ("BOLD" in s0) and ("OBLIQUE" in s0):
                return CourierBoldItalic()
            if "BOLD" in s0:
                return CourierBold()
            if "ITALIC" in s0:
                return CourierItalic()
            if "OBLIQUE" in s0:
                return CourierItalic()
            return Courier()

        # HELVETICA
        if "HELVETICA" in s0:
            if ("BOLD" in s0) and ("ITALIC" in s0):
                return HelveticaBoldItalic()
            if ("BOLD" in s0) and ("OBLIQUE" in s0):
                return HelveticaBoldItalic()
            if "BOLD" in s0:
                return HelveticaBold()
            if "ITALIC" in s0:
                return HelveticaItalic()
            if "OBLIQUE" in s0:
                return HelveticaItalic()
            return Helvetica()

        # TIMES
        if "TIMES" in s0:
            if ("BOLD" in s0) and ("ITALIC" in s0):
                return TimesBoldItalic()
            if ("BOLD" in s0) and ("OBLIQUE" in s0):
                return TimesBoldItalic()
            if "BOLD" in s0:
                return TimesBold()
            if "ITALIC" in s0:
                return TimesItalic()
            if "OBLIQUE" in s0:
                return TimesItalic()
            return Times()

        # SYMBOL
        if "SYMBOL" in s0:
            return Symbol()

        # ZAPFDINGBATS
        if "ZAPFDINGBATS" in s0:
            return ZapfDingbats()

        # default
        return None

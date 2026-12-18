#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define the PDF Type 1 simple font."""

from borb.pdf.font.simple_font.simple_font import SimpleFont
from borb.pdf.primitives import name


class Type1Font(SimpleFont):
    """Represent a PDF simple font with the Type1 subtype."""

    #
    # CONSTRUCTOR
    #

    def __init__(self):
        """Set the PDF font subtype to Type1."""
        super().__init__()
        self[name("Subtype")] = name("Type1")
        self[name("Type")] = name("Font")

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

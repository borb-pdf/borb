#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Base type for arranging layout elements on a PDF page."""

from __future__ import annotations


import typing

if typing.TYPE_CHECKING:
    from borb.pdf.layout_element.layout_element import LayoutElement


class PageLayout:
    """Define the interface for appending elements to a page layout."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def append_layout_element(self, layout_element: LayoutElement) -> PageLayout:
        """Return this layout without placing the element.

        Subclasses override this method to position and paint elements.
        """
        return self

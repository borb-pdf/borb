#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Represent PDF pages and their dictionary entries."""

from __future__ import annotations

import typing

from borb.pdf.primitives import stream, name

if typing.TYPE_CHECKING:
    from borb.pdf.document import Document


class Page(dict):
    """Store the dictionary entries for a PDF page."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, height_in_points: int = 842, width_in_points: int = 595):
        """Initialize a page with empty resources and a content stream.

        :param height_in_points: The height of the media box in points.
        :param width_in_points: The width of the media box in points.
        """
        super().__init__()
        self["Contents"] = stream()
        # self["CropBox"] = [0, 0, width_in_points, height_in_points]
        self["MediaBox"] = [0, 0, width_in_points, height_in_points]
        self["ProcSet"] = [name("PDF"), name("Text")]
        self["Resources"] = {}
        self["Rotate"] = 0
        self["Type"] = name("Page")
        self.__document: typing.Optional[Document] = None

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_document(self) -> typing.Optional[Document]:
        """Return the linked document, or None if no document has been linked."""
        return self.__document

    def get_size(self) -> typing.Tuple[int, int]:
        """Return the upper-right media box coordinates as integers, in points.

        For a media box whose lower-left corner is at the origin, these are
        the width and height.
        """
        return int(self["MediaBox"][2]), int(self["MediaBox"][3])

    def rotate_left(self) -> Page:
        """Subtract 90 degrees from the page rotation and return this page."""
        self["Rotate"] = (self.get("Rotate", 0) + 270) % 360
        if self["Rotate"] == 0:
            self.pop("Rotate")
        return self

    def rotate_right(self) -> Page:
        """Add 90 degrees to the page rotation and return this page."""
        self["Rotate"] = (self.get("Rotate", 0) + 90) % 360
        if self["Rotate"] == 0:
            self.pop("Rotate")
        return self

    def uses_color_images(self) -> bool:
        """Return whether the page-level ProcSet lists ImageC."""
        return "ImageC" in self.get("ProcSet", [])

    def uses_grayscale_images(self) -> bool:
        """Return whether the page-level ProcSet lists ImageB."""
        return "ImageB" in self.get("ProcSet", [])

    def uses_indexed_images(self) -> bool:
        """Return whether the page-level ProcSet lists ImageI."""
        return "ImageI" in self.get("ProcSet", [])

    def uses_painting_and_graphics_state(self) -> bool:
        """Return whether the page-level ProcSet lists PDF."""
        return "PDF" in self.get("ProcSet", [])

    def uses_text(self) -> bool:
        """Return whether the page-level ProcSet lists Text."""
        return "Text" in self.get("ProcSet", [])

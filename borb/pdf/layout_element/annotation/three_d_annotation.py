#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Embed U3D models in a PDF page."""

import pathlib
import typing

from borb.pdf.layout_element.annotation.annotation import Annotation
from borb.pdf.layout_element.image.image import Image
from borb.pdf.layout_element.layout_element import LayoutElement
from borb.pdf.page import Page
from borb.pdf.primitives import name, stream


class ThreeDAnnotation(Annotation):
    """Embed a U3D model with a static poster for its inactive appearance."""

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        model: typing.Union[bytes, pathlib.Path],
        poster: typing.Union[bytes, pathlib.Path],
        *,
        contents: typing.Optional[str] = None,
        horizontal_alignment: LayoutElement.HorizontalAlignment = LayoutElement.HorizontalAlignment.LEFT,
        size: typing.Tuple[int, int] = (240, 180),
        vertical_alignment: LayoutElement.VerticalAlignment = LayoutElement.VerticalAlignment.TOP,
    ) -> None:
        """Create a 3D annotation that activates only on user action.

        :param model:                   An existing U3D file or its bytes. No conversion is performed.
        :param poster:                  An image file or its bytes, fitted to the annotation rectangle.
                                        Loading the poster uses the same optional Pillow dependency as Image.
        :param contents:                Optional human-readable description of the model.
        :param horizontal_alignment:    Horizontal alignment within the placement box.
        :param size:                    Width and height in points. Match the poster's aspect ratio to avoid stretching it.
        :param vertical_alignment:      Vertical alignment within the placement box.
        :raises ValueError:             If the size is not positive or the U3D signature is missing.
        """
        # The annotation rectangle must have a positive width.
        if size[0] <= 0:
            raise ValueError("A 3D annotation must have a positive width and height.")

        # The annotation rectangle must have a positive height.
        if size[1] <= 0:
            raise ValueError("A 3D annotation must have a positive width and height.")

        model_bytes = model.read_bytes() if isinstance(model, pathlib.Path) else model
        if not model_bytes.startswith(b"U3D\x00"):
            raise ValueError("The 3D annotation model must be a U3D file.")

        super().__init__(
            contents=contents,
            horizontal_alignment=horizontal_alignment,
            size=size,
            vertical_alignment=vertical_alignment,
        )

        self["Subtype"] = name("3D")
        self["3DD"] = stream(
            {
                name("Type"): name("3D"),
                name("Subtype"): name("U3D"),
                name("DecodedBytes"): model_bytes,
            }
        )
        self["3DA"] = {name("A"): name("XA")}  # Explicit activation; never autoplay.
        self["F"] = 4  # Print the annotation's normal appearance.

        # Paint into a temporary page so the poster has its own resources and
        # local coordinates. Only the appearance, not the page, is embedded.
        poster_page = Page(height_in_points=size[1], width_in_points=size[0])
        Image(poster, size=size).paint(
            available_space=(0, 0, size[0], size[1]), page=poster_page
        )
        appearance: stream = poster_page["Contents"]
        appearance["Type"] = name("XObject")
        appearance["Subtype"] = name("Form")
        appearance["BBox"] = [0, 0, size[0], size[1]]
        appearance["Resources"] = poster_page["Resources"]
        self["AP"] = {name("N"): appearance}

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

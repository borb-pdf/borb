#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Invisible spacer with a fixed size."""

from __future__ import annotations

import typing

from borb.pdf.layout_element.layout_element import LayoutElement

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.page import Page


class Space(LayoutElement):
    """Invisible spacer with a fixed size."""

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        size: typing.Tuple[int, int],
        background_color: typing.Optional[Color] = None,
        border_color: typing.Optional[Color] = None,
        border_dash_pattern: typing.Optional[typing.List[int]] = None,
        border_dash_phase: int = 0,
        border_radius_bottom_left: int = 0,
        border_radius_bottom_right: int = 0,
        border_radius_top_left: int = 0,
        border_radius_top_right: int = 0,
        border_width_bottom: int = 0,
        border_width_left: int = 0,
        border_width_right: int = 0,
        border_width_top: int = 0,
        horizontal_alignment: LayoutElement.HorizontalAlignment = LayoutElement.HorizontalAlignment.LEFT,
        margin_bottom: int = 0,
        margin_left: int = 0,
        margin_right: int = 0,
        margin_top: int = 0,
        padding_bottom: int = 0,
        padding_left: int = 0,
        padding_right: int = 0,
        padding_top: int = 0,
        vertical_alignment: LayoutElement.VerticalAlignment = LayoutElement.VerticalAlignment.TOP,
    ):
        """
        Initialize a Space element with a specified size and alignment.

        This element only uses `size`, `horizontal_alignment`, and `vertical_alignment`.
        Other parameters (e.g., background, borders, margins, padding) are ignored.

        :param size: A tuple (width, height) representing the size of the space. Width and height must be non-negative.
        :param horizontal_alignment: Horizontal alignment of the space (default: LEFT).
        :param vertical_alignment: Vertical alignment of the space (default: TOP).
        """
        super().__init__(
            background_color=background_color,
            border_color=border_color,
            border_dash_pattern=border_dash_pattern,
            border_dash_phase=border_dash_phase,
            border_radius_bottom_left=border_radius_bottom_left,
            border_radius_bottom_right=border_radius_bottom_right,
            border_radius_top_left=border_radius_top_left,
            border_radius_top_right=border_radius_top_right,
            border_width_bottom=border_width_bottom,
            border_width_left=border_width_left,
            border_width_right=border_width_right,
            border_width_top=border_width_top,
            horizontal_alignment=horizontal_alignment,
            margin_bottom=margin_bottom,
            margin_left=margin_left,
            margin_right=margin_right,
            margin_top=margin_top,
            padding_bottom=padding_bottom,
            padding_left=padding_left,
            padding_right=padding_right,
            padding_top=padding_top,
            vertical_alignment=vertical_alignment,
        )
        assert size[0] >= 0, "'width' must be non-negative."
        assert size[1] >= 0, "'height' must be non-negative."
        self.__size: typing.Tuple[int, int] = size

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_size(
        self, available_space: typing.Tuple[int, int]
    ) -> typing.Tuple[int, int]:
        """Return the configured size. The available space is unused.

        :param available_space: Available (width, height) in points.
        :return: Element (width, height) in points.
        """
        return self.__size

    def paint(
        self, available_space: typing.Tuple[int, int, int, int], page: Page
    ) -> None:
        """Record the space occupied by the spacer without drawing content.

        :param available_space: Placement box as (x, y, width, height), in points.
        :param page: Page to update.
        """
        w: int = self.__size[0]
        h: int = self.__size[1]

        background_x: int = available_space[0]
        if self.get_horizontal_alignment() == LayoutElement.HorizontalAlignment.MIDDLE:
            background_x = available_space[0] + (available_space[2] - w) // 2
        elif self.get_horizontal_alignment() == LayoutElement.HorizontalAlignment.RIGHT:
            background_x = available_space[0] + (available_space[2] - w)

        background_y: int = available_space[1]
        if self.get_vertical_alignment() == LayoutElement.VerticalAlignment.MIDDLE:
            background_y = available_space[1] + (available_space[3] - h) // 2
        elif self.get_vertical_alignment() == LayoutElement.VerticalAlignment.TOP:
            background_y = available_space[1] + (available_space[3] - h)

        self._LayoutElement__previous_paint_box = (background_x, background_y, w, h)

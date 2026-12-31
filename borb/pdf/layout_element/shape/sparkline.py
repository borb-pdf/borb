#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Compact vector chart for a series of numeric values."""

from __future__ import annotations

import math
import typing

from borb.pdf.color.x11_color import X11Color
from borb.pdf.layout_element.layout_element import LayoutElement

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.page import Page


class Sparkline(LayoutElement):
    """Draw a small line chart without axes, labels, or plotting dependencies."""

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        values: typing.Sequence[float],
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
        fill_color: typing.Optional[Color] = None,
        horizontal_alignment: LayoutElement.HorizontalAlignment = LayoutElement.HorizontalAlignment.LEFT,
        line_width: float = 1,
        margin_bottom: int = 0,
        margin_left: int = 0,
        margin_right: int = 0,
        margin_top: int = 0,
        padding_bottom: int = 0,
        padding_left: int = 0,
        padding_right: int = 0,
        padding_top: int = 0,
        size: typing.Tuple[int, int] = (100, 25),
        stroke_color: Color = X11Color.PRUSSIAN_BLUE,
        vertical_alignment: LayoutElement.VerticalAlignment = LayoutElement.VerticalAlignment.TOP,
    ):
        """Initialize a vector sparkline with equally spaced samples.

        The smallest and largest values span the chart height. A constant
        series is centered vertically, and a single value is drawn as a dot.

        :param values: Non-empty sequence of finite numeric values in time order.
        :param background_color: Optional background color of the element.
        :param border_color: Optional border color of the element.
        :param border_dash_pattern: Dash pattern of the border.
        :param border_dash_phase: Phase of the border dash pattern.
        :param border_radius_bottom_left: Bottom-left border radius in points.
        :param border_radius_bottom_right: Bottom-right border radius in points.
        :param border_radius_top_left: Top-left border radius in points.
        :param border_radius_top_right: Top-right border radius in points.
        :param border_width_bottom: Bottom border width in points.
        :param border_width_left: Left border width in points.
        :param border_width_right: Right border width in points.
        :param border_width_top: Top border width in points.
        :param fill_color: Optional color of the area below the line.
        :param horizontal_alignment: Horizontal alignment of the element.
        :param line_width: Width of the plotted line in points.
        :param margin_bottom: Bottom margin in points.
        :param margin_left: Left margin in points.
        :param margin_right: Right margin in points.
        :param margin_top: Top margin in points.
        :param padding_bottom: Bottom padding in points.
        :param padding_left: Left padding in points.
        :param padding_right: Right padding in points.
        :param padding_top: Top padding in points.
        :param size: Width and height of the chart, excluding padding, in points.
        :param stroke_color: Color of the plotted line and final value marker. Defaults to X11Color.PRUSSIAN_BLUE.
        :param vertical_alignment: Vertical alignment of the element.
        :raises ValueError: If values, size, or line width are invalid.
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
        try:
            self.__values: typing.Tuple[float, ...] = tuple(float(v) for v in values)
        except (OverflowError, TypeError, ValueError) as error:
            raise ValueError("A sparkline requires finite numeric values.") from error
        if not self.__values or not all(math.isfinite(x) for x in self.__values):
            raise ValueError("A sparkline requires at least one finite value.")
        if size[0] <= 0 or size[1] <= 0:
            raise ValueError("Sparkline width and height must be positive.")
        if not math.isfinite(line_width) or not 0 < line_width <= min(size) / 2:
            raise ValueError(
                "Sparkline line width must be positive and no more than half the chart size."
            )
        self.__fill_color: typing.Optional[Color] = fill_color
        self.__line_width: float = line_width
        self.__size: typing.Tuple[int, int] = size
        self.__stroke_color: Color = stroke_color

    #
    # PRIVATE
    #

    def __get_points(
        self, x: float, y: float
    ) -> typing.List[typing.Tuple[float, float]]:
        # Reserve one line width at the extremities to contain the last-value dot.
        width: float = self.__size[0] - 2 * self.__line_width
        height: float = self.__size[1] - 2 * self.__line_width
        low: float = min(self.__values)
        high: float = max(self.__values)
        span: float = high - low

        # Avoid overflow when the series spans large positive and negative values.
        if not math.isfinite(span):
            values = [v / 2 for v in self.__values]
            low, high = min(values), max(values)
            span = high - low
        else:
            values = list(self.__values)

        return [
            (
                x
                + self.__line_width
                + width * (i / (len(values) - 1) if len(values) > 1 else 0.5),
                y + self.__line_width + height * ((v - low) / span if span else 0.5),
            )
            for i, v in enumerate(values)
        ]

    #
    # PUBLIC
    #

    def get_size(
        self, available_space: typing.Tuple[int, int]
    ) -> typing.Tuple[int, int]:
        """Return the configured sparkline size plus padding.

        :param available_space: Available width and height in points.
        :return: Element width and height in points.
        """
        return (
            self.__size[0] + self.get_padding_left() + self.get_padding_right(),
            self.__size[1] + self.get_padding_bottom() + self.get_padding_top(),
        )

    def paint(
        self, available_space: typing.Tuple[int, int, int, int], page: Page
    ) -> None:
        """Draw the sparkline as native PDF paths.

        :param available_space: Placement box as (x, y, width, height), in points.
        :param page: Page to update.
        """
        w, h = self.get_size((available_space[2], available_space[3]))
        x, y = available_space[:2]
        if self.get_horizontal_alignment() == LayoutElement.HorizontalAlignment.MIDDLE:
            x += (available_space[2] - w) // 2
        elif self.get_horizontal_alignment() == LayoutElement.HorizontalAlignment.RIGHT:
            x += available_space[2] - w
        if self.get_vertical_alignment() == LayoutElement.VerticalAlignment.MIDDLE:
            y += (available_space[3] - h) // 2
        elif self.get_vertical_alignment() == LayoutElement.VerticalAlignment.TOP:
            y += available_space[3] - h

        super()._paint_background_and_borders(page=page, rectangle=(x, y, w, h))
        self._LayoutElement__previous_paint_box = (x, y, w, h)

        # Build the chart path inside the padded box.
        points = self.__get_points(
            x=x + self.get_padding_left(), y=y + self.get_padding_bottom()
        )
        path: str = f"{points[0][0]:.7f} {points[0][1]:.7f} m\n" + "".join(
            f"{px:.7f} {py:.7f} l\n" for px, py in points[1:]
        )
        rgb = self.__stroke_color.to_rgb_color()
        instructions: typing.List[str] = [
            "q\n",
            "[] 0 d\n",
            "1 J\n1 j\n",
            f"{self.__line_width:.7f} w\n",
            f"{rgb.get_red() / 255:.7f} {rgb.get_green() / 255:.7f} "
            f"{rgb.get_blue() / 255:.7f} RG\n",
        ]

        # Fill below the trend, without stroking the closing edges.
        if self.__fill_color is not None and len(points) > 1:
            fill = self.__fill_color.to_rgb_color()
            baseline = y + self.get_padding_bottom()
            instructions += [
                f"{fill.get_red() / 255:.7f} {fill.get_green() / 255:.7f} "
                f"{fill.get_blue() / 255:.7f} rg\n",
                path,
                f"{points[-1][0]:.7f} {baseline:.7f} l\n",
                f"{points[0][0]:.7f} {baseline:.7f} l\nh\nf\n",
            ]

        if len(points) > 1:
            instructions += [path, "S\n"]

        # A round-capped zero-length segment produces a circular last-value marker.
        last_x, last_y = points[-1]
        instructions += [
            f"{2 * self.__line_width:.7f} w\n",
            f"{last_x:.7f} {last_y:.7f} m\n",
            f"{last_x:.7f} {last_y:.7f} l\nS\nQ\n",
        ]

        LayoutElement._append_newline_to_content_stream(page)
        LayoutElement._append_to_content_stream(
            page=page, bytes_or_string="".join(instructions)
        )

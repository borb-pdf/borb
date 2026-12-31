#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Base type and shared drawing helpers for PDF layout elements."""

from __future__ import annotations

import enum
import math
import typing

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.color.rgb_color import RGBColor
    from borb.pdf.conformance import Conformance
    from borb.pdf.document import Document
    from borb.pdf.page import Page


class LayoutElement:
    """Store styling, alignment, and placement state shared by layout elements."""

    class HorizontalAlignment(enum.Enum):
        """Enum for specifying horizontal alignment options."""

        LEFT = 1
        MIDDLE = 2
        RIGHT = 3

    class TextAlignment(enum.Enum):
        """Enum for specifying text alignment options."""

        CENTERED = 1
        JUSTIFIED = 2
        LEFT = 3
        RIGHT = 4

    class VerticalAlignment(enum.Enum):
        """Enum for specifying vertical alignment options."""

        BOTTOM = 1
        MIDDLE = 2
        TOP = 3

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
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
        horizontal_alignment: HorizontalAlignment = HorizontalAlignment.LEFT,
        margin_bottom: int = 0,
        margin_left: int = 0,
        margin_right: int = 0,
        margin_top: int = 0,
        padding_bottom: int = 0,
        padding_left: int = 0,
        padding_right: int = 0,
        padding_top: int = 0,
        vertical_alignment: VerticalAlignment = VerticalAlignment.TOP,
    ):
        """Initialize a new `LayoutElement` object that serves as a base class for all layout elements in a PDF.

        This constructor provides fundamental layout properties that can be customized for all
        derived elements, such as background color, border styles, margins, and padding.
        These properties dictate the visual appearance and positioning of layout elements within
        the PDF, allowing for a flexible and structured layout.

        :param background_color: Optional background color for the layout element.
        :param border_color: Optional border color for the layout element.
        :param border_dash_pattern: Dash pattern used for the borderlines of the element.
        :param border_dash_phase: Phase offset for the dash pattern in the borders.
        :param border_radius_bottom_left: Radius of the bottom left border of the element.
        :param border_radius_bottom_right: Radius of the bottom right border of the element.
        :param border_radius_top_left: Radius of the top left border of the element.
        :param border_radius_top_right: Radius of the top right border of the element.
        :param border_width_bottom: Width of the bottom border of the element.
        :param border_width_left: Width of the left border of the element.
        :param border_width_right: Width of the right border of the element.
        :param border_width_top: Width of the top border of the element.
        :param horizontal_alignment: Horizontal alignment of the element (default is LEFT).
        :param margin_bottom: Space between the element and the element below it.
        :param margin_left: Space between the element and the left page margin.
        :param margin_right: Space between the element and the right page margin.
        :param margin_top: Space between the element and the element above it.
        :param padding_bottom: Padding inside the element at the bottom.
        :param padding_left: Padding inside the element on the left side.
        :param padding_right: Padding inside the element on the right side.
        :param padding_top: Padding inside the element at the top.
        :param vertical_alignment: Vertical alignment of the element (default is TOP).
        """
        # fmt: off
        assert margin_bottom >= 0, "'margin_bottom' must be non-negative."
        assert margin_left >= 0, "'margin_left' must be non-negative."
        assert margin_right >= 0, "'margin_right' must be non-negative."
        assert margin_top >= 0, "'margin_top' must be non-negative."
        assert padding_bottom >= 0, "'padding_bottom' must be non-negative."
        assert padding_left >= 0, "'padding_left' must be non-negative."
        assert padding_right >= 0, "'padding_right' must be non-negative."
        assert padding_top >= 0, "'padding_top' must be non-negative."
        assert border_radius_bottom_left >= 0, "'border_radius_bottom_left' must be non-negative."
        assert border_radius_bottom_right >= 0, "'border_radius_bottom_right' must be non-negative."
        assert border_radius_top_left >= 0, "'border_radius_top_left' must be non-negative."
        assert border_radius_top_right >= 0, "'border_radius_top_right' must be non-negative."
        assert border_width_bottom >= 0, "'border_width_bottom' must be non-negative."
        assert border_width_left >= 0, "'border_width_left' must be non-negative."
        assert border_width_right >= 0, "'border_width_right' must be non-negative."
        assert border_width_top >= 0, "'border_width_top' must be non-negative."
        # fmt: on
        self.__background_color: typing.Optional[Color] = background_color
        self.__border_color: typing.Optional[Color] = border_color
        self.__border_dash_pattern: typing.List[int] = border_dash_pattern or []
        self.__border_dash_phase: int = border_dash_phase
        self.__border_radius_bottom_left: int = border_radius_bottom_left
        self.__border_radius_bottom_right: int = border_radius_bottom_right
        self.__border_radius_top_left: int = border_radius_top_left
        self.__border_radius_top_right: int = border_radius_top_right
        self.__border_width_bottom: int = border_width_bottom
        self.__border_width_left: int = border_width_left
        self.__border_width_right: int = border_width_right
        self.__border_width_top: int = border_width_top
        self.__horizontal_alignment: LayoutElement.HorizontalAlignment = (
            horizontal_alignment
        )
        self.__margin_bottom: int = margin_bottom
        self.__margin_left: int = margin_left
        self.__margin_right: int = margin_right
        self.__margin_top: int = margin_top
        self.__padding_bottom: int = padding_bottom
        self.__padding_left: int = padding_left
        self.__padding_right: int = padding_right
        self.__padding_top: int = padding_top
        self.__previous_paint_box: typing.Optional[typing.Tuple[int, int, int, int]] = (
            None
        )
        self.__vertical_alignment: LayoutElement.VerticalAlignment = vertical_alignment

    #
    # PRIVATE
    #

    @staticmethod
    def _append_newline_to_content_stream(page: Page) -> None:
        if "Contents" not in page:
            return
        from borb.pdf.primitives import stream

        last_stream: typing.Optional[stream] = None
        if isinstance(page["Contents"], stream):
            last_stream = page["Contents"]
        if isinstance(page["Contents"], list):
            last_stream = page["Contents"][-1]
        if last_stream is None:
            return
        if not isinstance(last_stream, stream):
            return
        if (
            len(last_stream["DecodedBytes"]) > 0
            and last_stream["DecodedBytes"][-1] != b"\n"[0]
        ):
            last_stream["DecodedBytes"] += b"\n"

    @staticmethod
    def _append_space_to_content_stream(page: Page) -> None:
        if "Contents" not in page:
            return
        from borb.pdf.primitives import stream

        last_stream: typing.Optional[stream] = None
        if isinstance(page["Contents"], stream):
            last_stream = page["Contents"]
        if isinstance(page["Contents"], list):
            last_stream = page["Contents"][-1]
        if last_stream is None:
            return
        if not isinstance(last_stream, stream):
            return
        if (
            len(last_stream["DecodedBytes"]) > 0
            and last_stream["DecodedBytes"][-1] != b" "[0]
        ):
            last_stream["DecodedBytes"] += b" "

    @staticmethod
    def _append_to_content_stream(
        page: Page, bytes_or_string: typing.Union[bytes, str]
    ) -> None:
        if "Contents" not in page:
            return

        # IF the input argument is a string
        # THEN convert it to bytes
        bytes_to_append = (
            bytes_or_string
            if isinstance(bytes_or_string, bytes)
            else bytes_or_string.encode("latin1")
        )

        # IF page / Contents is a stream
        # THEN append to the stream
        from borb.pdf.primitives import stream

        if isinstance(page["Contents"], stream):
            page["Contents"]["DecodedBytes"] += bytes_to_append
            return

        # IF page / Contents is an array
        # THEN append to the last stream of the array
        if isinstance(page["Contents"], list):
            last_stream: stream = page["Contents"][-1]
            if not isinstance(last_stream, stream):
                return
            last_stream["DecodedBytes"] += bytes_to_append
            return

    def _arc_points(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        start_angle: int,
        end_angle: int,
        line_width: int,
    ) -> typing.List[typing.Tuple[float, float, int]]:
        if 0 <= start_angle < 90:
            radius: int = self.__border_radius_top_right
            cx: int = x + w - radius
            cy: int = y + h - radius
        elif 90 <= start_angle < 180:
            radius = self.__border_radius_top_left
            cx = x + radius
            cy = y + h - radius
        elif 180 <= start_angle < 270:
            radius = self.__border_radius_bottom_left
            cx = x + radius
            cy = y + radius
        else:
            radius = self.__border_radius_bottom_right
            cx = x + w - radius
            cy = y + radius
        return [
            (
                round(cx + math.cos(math.radians(a)) * radius, 7),
                round(cy + math.sin(math.radians(a)) * radius, 7),
                line_width,
            )
            for a in range(start_angle, end_angle)
        ]

    @staticmethod
    def _begin_marked_content_with_dictionary(
        page: Page,
        structure_element_type: str,
        alt: typing.Optional[str] = None,
    ) -> None:
        # check whether the conformance level requires us to do this
        document: typing.Optional[Document] = page.get_document()
        if document is None:
            return
        conformance: typing.Optional[Conformance] = document.get_conformance_at_create()
        if conformance is None:
            return
        if not conformance.requires_tagged_pdf():
            return

        # leading newline (if needed)
        LayoutElement._append_newline_to_content_stream(page=page)

        # find existing BDC declarations
        # TODO: handle Page / Contents / <list>
        import re

        mcids: typing.Set[int] = set()
        for m in re.finditer(
            r"/([A-Za-z0-9]+)\s*<<[^>]*?/MCID\s+(\d+)[^>]*?>>\s*BDC",
            page["Contents"]["DecodedBytes"].decode("latin1"),
        ):
            try:
                mcids.add(int(m[2]))
            except:
                pass

        # determine next MCID
        next_mcid: int = max([x for x in mcids] + [0]) + 1

        # inject "/P << /MCID 0 >> BDC"
        # fmt: off
        if alt is None:
            LayoutElement._append_to_content_stream(page=page, bytes_or_string=f"/{structure_element_type} << /MCID {next_mcid} >> BDC\n")
        else:
            LayoutElement._append_to_content_stream(page=page, bytes_or_string=f"/{structure_element_type} << /MCID {next_mcid} /Alt {alt} >> BDC\n")
        # fmt: on

    @staticmethod
    def _end_marked_content(page: Page) -> None:
        # check whether the conformance level requires us to do this
        document: typing.Optional[Document] = page.get_document()
        if document is None:
            return
        conformance: typing.Optional[Conformance] = document.get_conformance_at_create()
        if conformance is None:
            return
        if not conformance.requires_tagged_pdf():
            return

        # leading newline (if needed)
        LayoutElement._append_newline_to_content_stream(page=page)

        # inject "EMC"
        LayoutElement._append_to_content_stream(page=page, bytes_or_string=f"EMC\n")

    def _paint_background_and_borders(
        self, page: Page, rectangle: typing.Tuple[int, int, int, int]
    ) -> None:
        x: int = rectangle[0]
        y: int = rectangle[1]
        w: int = rectangle[2]
        h: int = rectangle[3]

        # IF there are no borders AND no background
        # THEN do nothing
        if (
            self.__border_width_bottom
            == self.__border_width_left
            == self.__border_width_right
            == self.__border_width_top
            == 0
            and self.__background_color is None
        ):
            return

        # leading newline (if needed)
        LayoutElement._append_newline_to_content_stream(page)

        # store the graphics state
        LayoutElement._append_to_content_stream(page=page, bytes_or_string="q\n")

        # IF the background color is specified
        # THEN write the operator to set the background color
        if self.__background_color is not None:
            rgb_background_color: RGBColor = self.__background_color.to_rgb_color()
            LayoutElement._append_to_content_stream(
                page=page,
                bytes_or_string=f"{round(rgb_background_color.get_red() / 255, 7)} "
                f"{round(rgb_background_color.get_green() / 255, 7)} "
                f"{round(rgb_background_color.get_blue() / 255, 7)} rg\n",
            )

        # IF the border color is specified
        # THEN write the operator to set the border color
        if self.__border_color is not None:
            rgb_border_color: RGBColor = self.__border_color.to_rgb_color()
            LayoutElement._append_to_content_stream(
                page=page,
                bytes_or_string=f"{round(rgb_border_color.get_red() / 255, 7)} "
                f"{round(rgb_border_color.get_green() / 255, 7)} "
                f"{round(rgb_border_color.get_blue() / 255, 7)} RG\n",
            )

        # set dash pattern
        # fmt: off
        LayoutElement._append_to_content_stream(page=page, bytes_or_string=f"{self.__border_dash_pattern} {self.__border_dash_phase} d\n")
        # fmt: on

        # construct a path (tuples of x, y, line width)
        # fmt: off
        path: typing.List[typing.Tuple[float, float, int]] = []
        path += [(x, y + self.__border_radius_bottom_left, self.__border_width_left)]
        path += [(x, y + h - self.__border_radius_top_left, self.__border_width_left)]
        if self.__border_radius_top_left != 0:
            path += self._arc_points(x, y, w, h, 90, 180, self.__border_width_left)[::-1]
        path += [(x + self.__border_radius_top_left, y + h, self.__border_width_top)]
        path += [(x + w - self.__border_radius_top_right, y + h, self.__border_width_top)]
        if self.__border_radius_top_right != 0:
            path += self._arc_points(x, y, w, h, 0, 90, self.__border_width_top)[::-1]
        path += [(x + w, y + h - self.__border_radius_top_right, self.__border_width_right)]
        path += [(x + w, y + self.__border_radius_bottom_right, self.__border_width_right)]
        if self.__border_radius_bottom_right != 0:
            path += self._arc_points(x, y, w, h, 270, 360, self.__border_width_right)[::-1]
        path += [(x + w - self.__border_radius_bottom_right, y, self.__border_width_bottom)]
        path += [(x + self.__border_radius_bottom_left, y, self.__border_width_bottom)]
        if self.__border_radius_bottom_left != 0:
            path += self._arc_points(x, y, w, h, 180, 270, self.__border_width_bottom)[::-1]
        path += [path[0]]
        # fmt: on

        # fill
        if self.__background_color is not None:
            LayoutElement._append_to_content_stream(
                page=page,
                bytes_or_string=f"{round(path[0][0], 7)} {round(path[0][1], 7)} m\n",
            )
            for px, py, _ in path[1:]:
                LayoutElement._append_to_content_stream(
                    page=page, bytes_or_string=f"{round(px, 7)} {round(py, 7)} l\n"
                )
            LayoutElement._append_to_content_stream(page=page, bytes_or_string="f\n")

        # stroke
        if any([w > 0 for _, _, w in path]):

            # set width
            LayoutElement._append_to_content_stream(
                page=page, bytes_or_string=f"{path[0][2]} w\n"
            )
            prev_width: float = path[0][2]

            # start path
            LayoutElement._append_to_content_stream(
                page=page,
                bytes_or_string=f"{round(path[0][0], 7)} {round(path[0][1], 7)} m\n",
            )

            # move to next points
            for px, py, pwidth in path[1:]:

                # IF the width changes
                # THEN close the previous path and begin a new one
                if pwidth != prev_width:
                    # close path
                    if prev_width != 0:
                        LayoutElement._append_to_content_stream(
                            page=page,
                            bytes_or_string=f"{round(px, 7)} {round(py, 7)} l\n",
                        )
                        LayoutElement._append_to_content_stream(
                            page=page, bytes_or_string="S\n"
                        )

                    # set the new width
                    LayoutElement._append_to_content_stream(
                        page=page, bytes_or_string=f"{pwidth} w\n"
                    )
                    prev_width = pwidth

                    # begin the new path
                    LayoutElement._append_to_content_stream(
                        page=page, bytes_or_string=f"{round(px, 7)} {round(py, 7)} m\n"
                    )

                # default: append to path
                if pwidth > 0:
                    LayoutElement._append_to_content_stream(
                        page=page, bytes_or_string=f"{round(px, 7)} {round(py, 7)} l\n"
                    )

            # stroke
            LayoutElement._append_to_content_stream(page=page, bytes_or_string="S\n")

        # restore the graphics state
        LayoutElement._append_to_content_stream(page=page, bytes_or_string="Q\n")
        return

    def _set_previous_paint_box(
        self, previous_paint_box: typing.Optional[typing.Tuple[int, int, int, int]]
    ) -> None:
        """Record the most recent (x, y, width, height), or clear it with None."""
        self.__previous_paint_box = previous_paint_box

    #
    # PUBLIC
    #

    def get_background_color(self) -> typing.Optional[Color]:
        """Return the background color, or None if unset."""
        return self.__background_color

    def get_border_color(self) -> typing.Optional[Color]:
        """Return the border color, or None if unset."""
        return self.__border_color

    def get_border_dash_pattern(self) -> typing.List[int]:
        """Return the border dash lengths. An empty list means a solid line."""
        return self.__border_dash_pattern

    def get_border_dash_phase(self) -> int:
        """Return the starting offset in the border dash pattern."""
        return self.__border_dash_phase

    def get_border_width_bottom(self) -> int:
        """Return the bottom border width."""
        return self.__border_width_bottom

    def get_border_width_left(self) -> int:
        """Return the left border width."""
        return self.__border_width_left

    def get_border_width_right(self) -> int:
        """Return the right border width."""
        return self.__border_width_right

    def get_border_width_top(self) -> int:
        """Return the top border width."""
        return self.__border_width_top

    def get_horizontal_alignment(self) -> HorizontalAlignment:
        """Return how the element aligns horizontally within the available space."""
        return self.__horizontal_alignment

    def get_margin_bottom(self) -> int:
        """Return the bottom margin."""
        return self.__margin_bottom

    def get_margin_left(self) -> int:
        """Return the left margin."""
        return self.__margin_left

    def get_margin_right(self) -> int:
        """Return the right margin."""
        return self.__margin_right

    def get_margin_top(self) -> int:
        """Return the top margin."""
        return self.__margin_top

    def get_padding_bottom(self) -> int:
        """Return the bottom padding."""
        return self.__padding_bottom

    def get_padding_left(self) -> int:
        """Return the left padding."""
        return self.__padding_left

    def get_padding_right(self) -> int:
        """Return the right padding."""
        return self.__padding_right

    def get_padding_top(self) -> int:
        """Return the top padding."""
        return self.__padding_top

    def get_previous_paint_box(
        self,
    ) -> typing.Optional[typing.Tuple[int, int, int, int]]:
        """Return the last recorded (x, y, width, height), or None if unset."""
        return self.__previous_paint_box

    def get_size(
        self, available_space: typing.Tuple[int, int]
    ) -> typing.Tuple[int, int]:
        """Return (0, 0) by default. Override this method to measure an element.

        :param available_space: Available (width, height) in points.
        :return: Element (width, height) in points.
        """
        return 0, 0

    def get_vertical_alignment(self) -> VerticalAlignment:
        """Return how the element aligns vertically within the available space."""
        return self.__vertical_alignment

    def paint(
        self, available_space: typing.Tuple[int, int, int, int], page: Page
    ) -> None:
        """Leave the page unchanged by default.

        Override this method to paint an element.

        :param available_space: Placement box as (x, y, width, height), in points.
        :param page: Target page.
        """
        return

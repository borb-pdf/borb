#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Bulleted list of layout elements."""

from __future__ import annotations

import functools
import typing

from borb.pdf.color.x11_color import X11Color
from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts
from borb.pdf.layout_element.layout_element import LayoutElement
from borb.pdf.layout_element.list.list import List
from borb.pdf.layout_element.text.chunk import Chunk
from borb.pdf.layout_element.text.heterogeneous_paragraph import HeterogeneousParagraph
from borb.pdf.layout_element.text.homogeneous_paragraph import HomogeneousParagraph

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.page import Page


class UnorderedList(List):
    """Bulleted list of layout elements."""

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
        """Initialize a new `UnorderedList` object for rendering list elements in a PDF.

        This constructor allows customization of various layout and style properties
        for the list, such as margins, padding, borders, and alignment. These properties
        define the appearance and positioning of the list within the PDF page.

        :param background_color: Optional background color for the list container.
        :param border_color: Optional border color for the list container.
        :param border_dash_pattern: Dash pattern used for the list borderlines.
        :param border_dash_phase: Phase offset for the dash pattern in the list borders.
        :param border_radius_bottom_left: Radius of the bottom left border of the element.
        :param border_radius_bottom_right: Radius of the bottom right border of the element.
        :param border_radius_top_left: Radius of the top left border of the element.
        :param border_radius_top_right: Radius of the top right border of the element.
        :param border_width_bottom: Width of the bottom border of the list.
        :param border_width_left: Width of the left border of the list.
        :param border_width_right: Width of the right border of the list.
        :param border_width_top: Width of the top border of the list.
        :param horizontal_alignment: Horizontal alignment of the list (default is LEFT).
        :param margin_bottom: Space between the list and the element below it.
        :param margin_left: Space between the list and the left page margin.
        :param margin_right: Space between the list and the right page margin.
        :param margin_top: Space between the list and the element above it.
        :param padding_bottom: Padding inside the list container at the bottom.
        :param padding_left: Padding inside the list container on the left side.
        :param padding_right: Padding inside the list container on the right side.
        :param padding_top: Padding inside the list container at the top.
        :param vertical_alignment: Vertical alignment of the list (default is TOP).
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
        self.__index_items: typing.List[Chunk] = []
        self.__nesting_level: int = 0

    #
    # PRIVATE
    #

    def __append_index_element(self, element: LayoutElement) -> None:
        index_font_size: int = 12
        index_font_color: Color = X11Color.BLACK
        if isinstance(element, (Chunk, HomogeneousParagraph)):
            index_font_size = element.get_font_size()
            index_font_color = element.get_font_color()
        elif isinstance(element, HeterogeneousParagraph):
            first_chunk = next(
                (ch for ch in element._get_chunks() if isinstance(ch, Chunk)), None
            )
            if first_chunk is not None:
                index_font_size = first_chunk.get_font_size()
                index_font_color = first_chunk.get_font_color()

        if isinstance(element, UnorderedList):
            element.__nesting_level = self.__nesting_level + 1
            element.__re_build_index_elements_for_nesting_level_update()

        bullet_size = max(1, round(index_font_size * 0.6))
        bullet_text = ["●", "❍", "✱"][self.__nesting_level % 3]
        bullet_font = Standard14Fonts.get("ZapfDingbats")
        assert bullet_font is not None
        # Retain the original marker's reserved width and height so smaller
        # bullets do not change the wrapping or indentation of existing text.
        spare_width = bullet_font.get_width(
            text=bullet_text, font_size=index_font_size
        ) - bullet_font.get_width(text=bullet_text, font_size=bullet_size)
        optical_offset = round(bullet_size / 8)
        self.__index_items.append(
            Chunk(
                bullet_text,
                font=bullet_font,
                font_color=index_font_color,
                font_size=bullet_size,
                padding_bottom=optical_offset,
                padding_left=spare_width // 2,
                padding_right=spare_width - spare_width // 2,
                padding_top=index_font_size - bullet_size - optical_offset,
                horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            )
        )

    def __get_first_item_baseline_offset(
        self, available_space: typing.Tuple[int, int]
    ) -> int:
        # Measure the first row of a nested list in its actual content column.
        w, h = self.get_size(available_space)
        w0 = max(ch.get_size(available_space)[0] for ch in self.__index_items)
        w1 = w - w0 - 5 - self.get_padding_left() - self.get_padding_right()
        element = self._List__list_items[0]  # type: ignore[attr-defined]
        index_h = self.__index_items[0].get_size((w0, h))[1]
        elem_h = element.get_size((w1, h))[1]
        offset = self.__get_item_baseline_offset(
            element, w1, max(elem_h, index_h), elem_h
        )
        return self.get_padding_top() + (offset if offset is not None else index_h)

    @staticmethod
    def __get_item_baseline_offset(
        element: LayoutElement, width: int, row_height: int, element_height: int
    ) -> typing.Optional[int]:
        # Measure from the top of the item's box to its first text baseline.
        offset: typing.Optional[int]
        if isinstance(element, Chunk):
            offset = element_height - element.get_padding_bottom()
        elif isinstance(element, HeterogeneousParagraph):
            offset = element._get_first_line_baseline_offset((width, row_height))
        elif isinstance(element, UnorderedList):
            offset = element.__get_first_item_baseline_offset((width, row_height))
        else:
            return None

        if offset is None:
            return None

        # Account for an item that is not top-aligned within its row.
        if element.get_vertical_alignment() == LayoutElement.VerticalAlignment.BOTTOM:
            offset += row_height - element_height
        elif element.get_vertical_alignment() == LayoutElement.VerticalAlignment.MIDDLE:
            offset += row_height - element_height - (row_height - element_height) // 2
        return offset

    def __re_build_index_elements_for_nesting_level_update(self) -> None:
        self.__index_items = []
        for element in self._List__list_items:  # type: ignore[attr-defined]
            self.__append_index_element(element)

    #
    # PUBLIC
    #

    def append_layout_element(self, layout_element: LayoutElement) -> List:
        """Append an item with a bullet and update nested list markers if needed.

        :param layout_element: Element to append.
        :return: This list, for chaining.
        """
        super().append_layout_element(layout_element)
        self.__append_index_element(layout_element)
        return self

    @functools.cache
    def get_size(
        self, available_space: typing.Tuple[int, int]
    ) -> typing.Tuple[int, int]:
        """Measure the bullets, the items, and the spacing between them.

        :param available_space: Available (width, height) in points.
        :return: Element (width, height) in points.
        """
        # fmt: off
        avail_w: int = available_space[0] - self.get_padding_right() - self.get_padding_left()
        avail_h: int = available_space[1] - self.get_padding_top() - self.get_padding_bottom()
        # fmt: on

        # figure out the width of the widest index
        index_sizes: typing.List[typing.Tuple[int, int]] = [
            e.get_size(available_space=(avail_w, avail_h)) for e in self.__index_items
        ]
        w0: int = max([w for w, _ in index_sizes])

        # figure out the width of the widest item
        margin_between_bullet_and_item: int = 5
        element_sizes: typing.List[typing.Tuple[int, int]] = [
            e.get_size(
                available_space=(avail_w - w0 - margin_between_bullet_and_item, avail_h)
            )
            for e in self._List__list_items  # type: ignore[attr-defined]
        ]
        w1: int = max([w for w, _ in element_sizes])

        # calculate total_height
        total_height = sum(
            [max(s0[1], s1[1]) for s0, s1 in zip(index_sizes, element_sizes)]
        )

        # return
        return (
            w0
            + margin_between_bullet_and_item
            + w1
            + self.get_padding_left()
            + self.get_padding_right(),
            total_height + self.get_padding_top() + self.get_padding_bottom(),
        )

    def paint(
        self, available_space: typing.Tuple[int, int, int, int], page: Page
    ) -> None:
        """Draw the unordered list with a bullet beside each item.

        :param available_space: Placement box as (x, y, width, height), in points.
        :param page: Page to update.
        """
        # figure out the size
        w, h = self.get_size(available_space=(available_space[2], available_space[3]))

        # figure out the width of the widest index
        w0: int = max(
            [
                i.get_size(available_space=(available_space[2], available_space[3]))[0]
                for i in self.__index_items
            ]
        )

        # figure out the width reserved for content items
        margin_between_bullet_and_item: int = 5
        w1: int = (
            w
            - margin_between_bullet_and_item
            - self.get_padding_left()
            - self.get_padding_right()
            - w0
        )

        # calculate where the background/borders need to be painted
        # fmt: off
        background_x: int = available_space[0]
        if self.get_horizontal_alignment() == LayoutElement.HorizontalAlignment.LEFT:
            background_x = available_space[0]
        elif self.get_horizontal_alignment() == LayoutElement.HorizontalAlignment.MIDDLE:
            background_x = available_space[0] + (available_space[2] - w) // 2
        elif self.get_horizontal_alignment() == LayoutElement.HorizontalAlignment.RIGHT:
            background_x = available_space[0] + (available_space[2] - w)
        # fmt: on

        background_y: int = available_space[1]
        if self.get_vertical_alignment() == LayoutElement.VerticalAlignment.BOTTOM:
            background_y = available_space[1]
        elif self.get_vertical_alignment() == LayoutElement.VerticalAlignment.MIDDLE:
            background_y = available_space[1] + (available_space[3] - h) // 2
        elif self.get_vertical_alignment() == LayoutElement.VerticalAlignment.TOP:
            background_y = available_space[1] + (available_space[3] - h)

        # BDC
        # fmt: off
        UnorderedList._begin_marked_content_with_dictionary(page=page, structure_element_type='L')  # type: ignore[attr-defined]
        # fmt: on

        # paint background/borders
        super()._paint_background_and_borders(
            page=page, rectangle=(background_x, background_y, w, h)
        )
        self._set_previous_paint_box((background_x, background_y, w, h))

        # loop over items, painting each in turn
        bottom_y: int = background_y + self.get_padding_bottom()
        for ch, el in [x for x in zip(self.__index_items, self._List__list_items)][::-1]:  # type: ignore[attr-defined]
            assert isinstance(ch, Chunk)
            assert isinstance(el, LayoutElement)

            # BDC
            # fmt: off
            UnorderedList._begin_marked_content_with_dictionary(page=page, structure_element_type='LI')  # type: ignore[attr-defined]
            # fmt: on

            # paint index element
            elem_w, elem_h = el.get_size(available_space=(w1, h))
            index_w, index_h = ch.get_size(available_space=(w0, h))
            row_height = max(elem_h, index_h)
            baseline_offset = self.__get_item_baseline_offset(
                el, w1, row_height, elem_h
            )
            index_y = (
                bottom_y
                + row_height
                - (baseline_offset if baseline_offset is not None else index_h)
            )
            ch.paint(
                available_space=(
                    background_x + self.get_padding_left(),
                    index_y,
                    w0,
                    index_h,
                ),
                page=page,
            )

            # paint item element
            el.paint(
                available_space=(
                    background_x
                    + self.get_padding_left()
                    + w0
                    + margin_between_bullet_and_item,
                    bottom_y,
                    w1,
                    max(elem_h, index_h),
                ),
                page=page,
            )

            # EMC
            UnorderedList._end_marked_content(page=page)  # type: ignore[attr-defined]

            # next element(s) should be lower
            bottom_y += max(index_h, elem_h)

        # EMC
        UnorderedList._end_marked_content(page=page)  # type: ignore[attr-defined]

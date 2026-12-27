#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Multiline text field for a PDF form."""

from __future__ import annotations

import typing

from borb.pdf.color.x11_color import X11Color
from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts
from borb.pdf.layout_element.form.form_field import FormField
from borb.pdf.layout_element.layout_element import LayoutElement
from borb.pdf.primitives import name, stream

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.color.rgb_color import RGBColor
    from borb.pdf.document import Document
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType


class TextArea(FormField):
    """Multiline text field for a PDF form."""

    #
    # CONSTRUCTOR
    #
    def __init__(
        self,
        background_color: typing.Optional[Color] = None,
        border_color: typing.Optional[Color] = X11Color.LIGHT_GRAY,
        border_dash_pattern: typing.Optional[typing.List[int]] = None,
        border_dash_phase: int = 0,
        border_radius_bottom_left: int = 0,
        border_radius_bottom_right: int = 0,
        border_radius_top_left: int = 0,
        border_radius_top_right: int = 0,
        border_width_bottom: int = 1,
        border_width_left: int = 1,
        border_width_right: int = 1,
        border_width_top: int = 1,
        default_value: str = "",
        field_name: typing.Optional[str] = None,
        font_color: Color = X11Color.BLACK,
        font_size: int = 12,
        horizontal_alignment: LayoutElement.HorizontalAlignment = LayoutElement.HorizontalAlignment.LEFT,
        margin_bottom: int = 0,
        margin_left: int = 0,
        margin_right: int = 0,
        margin_top: int = 0,
        number_of_lines: int = 5,
        padding_bottom: int = 0,
        padding_left: int = 0,
        padding_right: int = 0,
        padding_top: int = 0,
        value: str = "",
        vertical_alignment: LayoutElement.VerticalAlignment = LayoutElement.VerticalAlignment.TOP,
    ):
        """Initialize a TextArea component, representing a text area form field that can be inserted into a PDF document.

        :param background_color: Optional; The background color of the text area. If None, the background is transparent.
        :param border_color: Optional; The color of the border around the text area. If None, no border will be drawn.
        :param border_dash_pattern: A list of integers defining the dash pattern for the border. For example, [5, 3] creates a dashed border.
        :param border_dash_phase: The phase at which the dash pattern should start. Defaults to 0.
        :param border_radius_bottom_left: Radius of the bottom left border of the element.
        :param border_radius_bottom_right: Radius of the bottom right border of the element.
        :param border_radius_top_left: Radius of the top left border of the element.
        :param border_radius_top_right: Radius of the top right border of the element.
        :param border_width_bottom: Bottom border width in points. Defaults to 1.
        :param border_width_left: Left border width in points. Defaults to 1.
        :param border_width_right: Right border width in points. Defaults to 1.
        :param border_width_top: Top border width in points. Defaults to 1.
        :param default_value: The default text that appears in the text area when no user input is provided.
        :param field_name: Optional; The name of the text field. This can be used to identify the field within the PDF.
        :param font_color: The color of the text within the text area. Defaults to black.
        :param font_size: The size of the font used for the text within the text area. Defaults to 12.
        :param horizontal_alignment: Defines the horizontal alignment of the text. Can be LEFT, CENTER, or RIGHT. Defaults to LEFT.
        :param margin_bottom: The bottom margin of the text area in points. Defaults to 0.
        :param margin_left: The left margin of the text area in points. Defaults to 0.
        :param margin_right: The right margin of the text area in points. Defaults to 0.
        :param margin_top: The top margin of the text area in points. Defaults to 0.
        :param number_of_lines: The number of visible lines in the text area. Defaults to 5.
        :param padding_bottom: The bottom padding inside the text area in points. Defaults to 0.
        :param padding_left: The left padding inside the text area in points. Defaults to 0.
        :param padding_right: The right padding inside the text area in points. Defaults to 0.
        :param padding_top: The top padding inside the text area in points. Defaults to 0.
        :param value: The current value (text content) of the text area. Defaults to an empty string.
        :param vertical_alignment: Defines the vertical alignment of the text. Can be TOP, MIDDLE, or BOTTOM. Defaults to TOP.
        """
        assert (
            field_name is None or len(field_name) > 0
        ), "'field_name' must be a non-empty string or None."
        assert font_size > 0, "'font_size' must be non-negative."
        assert number_of_lines > 0, "'number_of_lines' must be non-negative."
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
        self.__value: str = value
        self.__default_value: str = default_value
        self.__font_size: int = font_size
        self.__number_of_lines: int = number_of_lines
        self.__field_name: typing.Optional[str] = field_name
        self.__font_color: Color = font_color
        self.__widget_dictionary: typing.Optional[typing.Dict[str, PDFType]] = None

    #
    # PRIVATE
    #

    def __init_widget_dictionary(
        self,
        available_space: typing.Tuple[int, int, int, int],
        document: Document,
        page: Page,
    ):
        font_color_rgb: RGBColor = self.__font_color.to_rgb_color()
        r: float = round(font_color_rgb.get_red() / 255, 8)
        g: float = round(font_color_rgb.get_green() / 255, 8)
        b: float = round(font_color_rgb.get_blue() / 255, 8)

        # fmt: off
        font_name: name = self._FormField__get_font_resource_name(font=Standard14Fonts.get("Helvetica"), page=page) # type: ignore[arg-type, attr-defined]
        # fmt: on

        self.__widget_dictionary = {
            name("AP"): {
                name("N"): stream(
                    {
                        name("BBox"): [0, 0, available_space[2], available_space[3]],
                        name(
                            "Bytes"
                        ): b"x\x9c\xd3\x0f\xa9Pp\xf2uVp\xf5u\x06\x00\x11\xa7\x02\xe3",
                        name("Filter"): name("FlateDecode"),
                        name("Length"): 19,
                        name("Resources"): document["Trailer"]["Root"]["AcroForm"][
                            "DR"
                        ],
                        name("Subtype"): name("Form"),
                        name("Type"): name("XObject"),
                    }
                )
            },
            name("DA"): f"{r} {g} {b} rg /{font_name} 12.000000 Tf",
            name("DR"): document["Trailer"]["Root"]["AcroForm"]["DR"],
            name("DV"): self.__default_value,
            name("F"): 4,
            name("Ff"): 4096,
            name("FT"): name("Tx"),
            name("Rect"): [],
            name("Subtype"): name("Widget"),
            name("T"): self.__field_name
            or self._FormField__get_auto_generated_field_name(page),  # type: ignore[attr-defined]
            name("Type"): name("Annot"),
            name("V"): self.__value,
        }

        # append field to page /Annots
        if "Annots" not in page:
            page[name("Annots")] = []
        page[name("Annots")] += [self.__widget_dictionary]

        # append field to catalog
        document["Trailer"]["Root"]["AcroForm"]["Fields"].append(self.__widget_dictionary)  # type: ignore[call-overload, index, union-attr]

    #
    # PUBLIC
    #

    def get_size(
        self, available_space: typing.Tuple[int, int]
    ) -> typing.Tuple[int, int]:
        """Return the available width or 64 points, whichever is greater.

        The height is the configured line count times 1.2 times the font size,
        truncated to an integer, plus vertical padding.

        :param available_space: Available (width, height) in points.
        :return: Element (width, height) in points.
        """
        return (
            max(available_space[0], 64),
            int(self.__number_of_lines * 1.2 * self.__font_size)
            + self.get_padding_top()
            + self.get_padding_bottom(),
        )

    def paint(
        self, available_space: typing.Tuple[int, int, int, int], page: Page
    ) -> None:
        """Draw the field and position its multiline widget when one exists.

        :param available_space: Placement box as (x, y, width, height), in points.
        :param page: Page to update.
        """
        # init self._widget_dictionary
        # fmt: off
        self.__init_widget_dictionary(available_space=available_space, document=page.get_document(), page=page) # type: ignore[arg-type]
        # fmt: on

        # calculate where the background/borders need to be painted
        # fmt: off
        w, h = self.get_size(available_space=(available_space[2], available_space[3]))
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
        TextArea._begin_marked_content_with_dictionary(page=page, structure_element_type='Form')  # type: ignore[attr-defined]
        # fmt: on

        # paint background/borders
        super()._paint_background_and_borders(
            page=page, rectangle=(background_x, background_y, w, h)
        )
        self._LayoutElement__previous_paint_box = (background_x, background_y, w, h)

        # calculate content x,y, width, height
        content_x: int = background_x + self.get_padding_left()
        content_y: int = background_y + self.get_padding_bottom()
        content_w: int = w - self.get_padding_right() - self.get_padding_left()
        content_h: int = h - self.get_padding_top() - self.get_padding_bottom()

        # set location
        # fmt: off
        if self.__widget_dictionary is not None:
            self.__widget_dictionary["AP"]["N"]["BBox"][2] = content_w  # type: ignore[call-overload, index]
            self.__widget_dictionary["AP"]["N"]["BBox"][3] = content_h  # type: ignore[call-overload, index]
            self.__widget_dictionary["Rect"] = [content_x,
                                               content_y,
                                               content_x + content_w,
                                               content_y + content_h]

        # EMC
        TextArea._end_marked_content(page=page)  # type: ignore[attr-defined]

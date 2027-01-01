#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Button field for a PDF form."""

from __future__ import annotations

import typing

from borb.pdf.color.x11_color import X11Color
from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts
from borb.pdf.layout_element.form.form_field import FormField
from borb.pdf.layout_element.layout_element import LayoutElement
from borb.pdf.primitives import name, stream

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.document import Document
    from borb.pdf.font.font import Font
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType


class Button(FormField):
    """Button field for a PDF form."""

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        text: str,
        background_color: typing.Optional[Color] = X11Color.LIGHT_GRAY,
        border_color: typing.Optional[Color] = X11Color.GRAY,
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
        padding_bottom: int = 7,
        padding_left: int = 7,
        padding_right: int = 7,
        padding_top: int = 7,
        value: str = "",
        vertical_alignment: LayoutElement.VerticalAlignment = LayoutElement.VerticalAlignment.TOP,
    ):
        """Configure a button field and its label.

        :param text: The text shown on the (javascript) Button
        :param background_color: Optional; The background color of the button. If None, the background is transparent.
        :param border_color: Optional; The color of the border around the button. If None, no border will be drawn.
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
        :param default_value: The default text that appears in the button when no user input is provided.
        :param field_name: Optional; The name of the text field. This can be used to identify the field within the PDF.
        :param font_color: The color of the text within the button. Defaults to black.
        :param font_size: The size of the font used for the text within the button. Defaults to 12.
        :param horizontal_alignment: Defines the horizontal alignment of the text. Can be LEFT, CENTER, or RIGHT. Defaults to LEFT.
        :param margin_bottom: The bottom margin of the button in points. Defaults to 0.
        :param margin_left: The left margin of the button in points. Defaults to 0.
        :param margin_right: The right margin of the button in points. Defaults to 0.
        :param margin_top: The top margin of the button in points. Defaults to 0.
        :param padding_bottom: Bottom padding in points. Defaults to 7.
        :param padding_left: Left padding in points. Defaults to 7.
        :param padding_right: Right padding in points. Defaults to 7.
        :param padding_top: Top padding in points. Defaults to 7.
        :param value: The current value (text content) of the button. Defaults to an empty string.
        :param vertical_alignment: Defines the vertical alignment of the text. Can be TOP, MIDDLE, or BOTTOM. Defaults to TOP.
        """
        assert (
            field_name is None or len(field_name) > 0
        ), "'field_name' must be a non-empty string or None."
        assert font_size > 0, "'font_size' must be non-negative."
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
        self.__text: str = text
        self.__value: str = value
        self.__default_value: str = default_value
        self.__font_size: int = font_size
        self.__field_name: typing.Optional[str] = field_name
        self.__font_color: Color = font_color
        self.__widget_dictionary: typing.Optional[typing.Dict[str, PDFType]] = None

    #
    # PRIVATE
    #

    def __get_auto_generated_field_name(self, document: Document) -> str:
        number_of_fields: int = len(
            document.get("Trailer", {})
            .get("Root", {})
            .get("AcroForm", {})
            .get("Fields", [])
        )
        return f"field-{number_of_fields:03d}"

    def __get_font_resource_name(self, font: Font, page: Page):
        # create resources if needed
        if "Resources" not in page:
            page[name("Resources")] = {}
        if "Font" not in page["Resources"]:
            page["Resources"][name("Font")] = {}

        # IF the font is already present
        # THEN return that particular font
        font_resource_name = [
            k for k, v in page["Resources"]["Font"].items() if v == font
        ]
        if len(font_resource_name) > 0:
            return font_resource_name[0]

        # IF the font is not yet present
        # THEN create it
        font_index = len(page["Resources"]["Font"]) + 1
        page["Resources"]["Font"][name("F%d" % font_index)] = font
        return name("F%d" % font_index)

    def _init_widget_dictionary(
        self,
        available_space: typing.Tuple[int, int, int, int],
        document: Document,
        page: Page,
    ) -> typing.Dict[str, PDFType]:
        """Initialize and return this button's widget dictionary."""
        if self.__widget_dictionary is not None:
            return self.__widget_dictionary

        # fmt: off
        font_name: name = self.__get_font_resource_name(font=Standard14Fonts.get("Helvetica"), page=page) # type: ignore[arg-type]
        # fmt: on

        # widget dictionary
        # fmt: off
        self.__widget_dictionary = {
            # name("P"): catalog,
            name("AA"): {name('D'): {name('Type'): name("Action"), name("S"): name("ResetForm")}},
            name('AP'): {
                name("N"): stream({
                    name("Bytes"): b"x\xda\xd3\x0f\xa9Pp\xf2uVp\xf5u\x06\x00\x11\xa7\x02\xe3",
                    name("Length"): 19,
                    name("Type"): name("XObject"),
                    name("Subtype"): name("Form"),
                    name("BBox"): [0, 0, 0, 0],
                    name("Filter"): name("FlateDecode"),
                    name("Resources"): {
                        name("ProcSet"): [name('PDF'), name('Text')],
                        name("Font"): {}
                    }
                })
            },
            name("DA"): f"0.23921 0.23921 0.23921 rg {font_name} {self.__font_size} Tf",
            name("DR"): {name("Font"): {
                font_name: {
                    name("BaseFont"): name("Helvetica"),
                    name("Encoding"): name("WinAnsiEncoding"),
                    name("Subtype"): name("Type1"),
                    name("Type"): name("Font"),
                }
            }
            },
            name("F"): 4,
            name("Ff"): 65536,
            name("FT"): name("Btn"),
            name("MK"): {name("BC"): [], name("BG"): [], name("CA"): '', },
            name("Q"): 1,
            name("Rect"): [0, 0, 0, 0],
            name("Subtype"): name("Widget"),
            name("T"): self.__field_name or self.__get_auto_generated_field_name(document),
            name("Type"): name("Annot"),
        }
        # fmt: on

        # append field to page /Annots
        if "Annots" not in page:
            page[name("Annots")] = []
        page[name("Annots")] += [self.__widget_dictionary]

        # append field to catalog
        catalog: typing.Dict[str, PDFType] = document["Trailer"]["Root"]  # type: ignore[attr-defined]
        if "AcroForm" not in catalog:
            catalog[name("AcroForm")] = {
                name("Fields"): [],
                name("DR"): {name("Font"): page["Resources"]["Font"]},
                name("NeedAppearances"): True,
            }
        catalog["AcroForm"]["Fields"].append(self.__widget_dictionary)  # type: ignore[call-overload, index, union-attr]

        return self.__widget_dictionary

    #
    # PUBLIC
    #

    def get_size(
        self, available_space: typing.Tuple[int, int]
    ) -> typing.Tuple[int, int]:
        """Measure the button label using a chunk configured with the button styling.

        :param available_space: Available (width, height) in points.
        :return: Element (width, height) in points.
        """
        from borb.pdf.layout_element.text.chunk import Chunk

        return Chunk(
            text=self.__text,
            border_width_bottom=self.get_border_width_bottom(),
            border_width_left=self.get_border_width_left(),
            border_width_right=self.get_border_width_top(),
            border_width_top=self.get_border_width_top(),
            font_size=self.__font_size,
            margin_bottom=self.get_margin_bottom(),
            margin_left=self.get_margin_left(),
            margin_right=self.get_margin_right(),
            margin_top=self.get_margin_top(),
            padding_bottom=self.get_padding_bottom(),
            padding_left=self.get_padding_left(),
            padding_right=self.get_padding_right(),
            padding_top=self.get_padding_top(),
        ).get_size(available_space=available_space)

    def paint(
        self, available_space: typing.Tuple[int, int, int, int], page: Page
    ) -> None:
        """Draw the button and position its widget when a widget has been created.

        :param available_space: Placement box as (x, y, width, height), in points.
        :param page: Page to update.
        """
        # init self._widget_dictionary
        # fmt: off
        self._init_widget_dictionary(available_space=available_space, document=page.get_document(), page=page) # type: ignore[arg-type]
        # fmt: on

        # BDC
        # fmt: off
        Button._begin_marked_content_with_dictionary(page=page, structure_element_type='Form')  # type: ignore[attr-defined]
        # fmt: on

        # paint
        from borb.pdf.layout_element.text.chunk import Chunk

        chunk: Chunk = Chunk(
            text=self.__text,
            background_color=self.get_background_color(),
            border_color=self.get_border_color(),
            border_dash_pattern=self.get_border_dash_pattern(),
            border_dash_phase=self.get_border_dash_phase(),
            border_width_bottom=self.get_border_width_bottom(),
            border_width_left=self.get_border_width_left(),
            border_width_right=self.get_border_width_top(),
            border_width_top=self.get_border_width_top(),
            font_size=self.__font_size,
            horizontal_alignment=self.get_horizontal_alignment(),
            margin_bottom=self.get_margin_bottom(),
            margin_left=self.get_margin_left(),
            margin_right=self.get_margin_right(),
            margin_top=self.get_margin_top(),
            padding_bottom=self.get_padding_bottom(),
            padding_left=self.get_padding_left(),
            padding_right=self.get_padding_right(),
            padding_top=self.get_padding_top(),
            vertical_alignment=self.get_vertical_alignment(),
        )
        chunk.paint(available_space=available_space, page=page)

        # set location
        # fmt: off
        previous_paint_box = chunk.get_previous_paint_box()
        self._set_previous_paint_box(previous_paint_box)
        assert previous_paint_box is not None
        x, y, w, h = previous_paint_box
        if self.__widget_dictionary is not None:
            self.__widget_dictionary["AP"]["N"]["BBox"][2] = w  # type: ignore[call-overload, index]
            self.__widget_dictionary["AP"]["N"]["BBox"][3] = h  # type: ignore[call-overload, index]
            self.__widget_dictionary["Rect"] = [x, y, x + w, y + h]
        # fmt: on

        # EMC
        Button._end_marked_content(page=page)  # type: ignore[attr-defined]

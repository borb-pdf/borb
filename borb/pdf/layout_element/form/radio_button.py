#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Radio button fields for PDF forms."""

from __future__ import annotations

import re
import typing

from borb.pdf.color.x11_color import X11Color
from borb.pdf.layout_element.form.form_field import FormField
from borb.pdf.layout_element.layout_element import LayoutElement
from borb.pdf.primitives import name, stream

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.page import Page


class RadioButton(FormField):
    """Represent one option in a mutually exclusive PDF form field."""

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        field_name: str,
        option_value: str,
        background_color: typing.Optional[Color] = None,
        border_color: Color = X11Color.BLACK,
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
        default_value: bool = False,
        horizontal_alignment: LayoutElement.HorizontalAlignment = LayoutElement.HorizontalAlignment.LEFT,
        margin_bottom: int = 0,
        margin_left: int = 0,
        margin_right: int = 0,
        margin_top: int = 0,
        mark_color: Color = X11Color.BLACK,
        padding_bottom: int = 0,
        padding_left: int = 0,
        padding_right: int = 0,
        padding_top: int = 0,
        size: int = 12,
        value: bool = False,
        vertical_alignment: LayoutElement.VerticalAlignment = LayoutElement.VerticalAlignment.TOP,
    ) -> None:
        """Initialize an option in the radio group identified by field_name.

        Place options with the same field name on any page of the same document.
        Use different option values within a group. At most one option can have
        value=True, and at most one can have default_value=True.

        :param background_color: Optional background color for the element. The circle uses white if no background color is specified.
        :param border_color: Color of the circle outline and layout borders.
        :param border_dash_pattern: Dash pattern for the layout border.
        :param border_dash_phase: Starting phase for the layout border dash pattern.
        :param border_radius_bottom_left: Radius of the bottom left layout corner, in points.
        :param border_radius_bottom_right: Radius of the bottom right layout corner, in points.
        :param border_radius_top_left: Radius of the top left layout corner, in points.
        :param border_radius_top_right: Radius of the top right layout corner, in points.
        :param border_width_bottom: Width of the bottom layout border, in points.
        :param border_width_left: Width of the left layout border, in points.
        :param border_width_right: Width of the right layout border, in points.
        :param border_width_top: Width of the top layout border, in points.
        :param default_value: Whether a form reset selects this option.
        :param field_name: Group name, using printable ASCII without dots, parentheses or backslashes.
        :param horizontal_alignment: Horizontal alignment within the layout.
        :param margin_bottom: Space below the element, in points.
        :param margin_left: Space to the left of the element, in points.
        :param margin_right: Space to the right of the element, in points.
        :param margin_top: Space above the element, in points.
        :param mark_color: Color of the selected dot.
        :param option_value: Value exported when selected. Use ASCII letters, digits, underscores or hyphens; the value Off is reserved.
        :param padding_bottom: Space below the widget, in points.
        :param padding_left: Space to the left of the widget, in points.
        :param padding_right: Space to the right of the widget, in points.
        :param padding_top: Space above the widget, in points.
        :param size: Diameter of the widget, in points.
        :param value: Whether the option is initially selected.
        :param vertical_alignment: Vertical alignment within the layout.
        :raises ValueError: If the field name, option value or size is invalid.
        """
        # A radio group needs a non-empty field name.
        if not field_name.strip():
            raise ValueError(
                "'field_name' must be non-empty printable ASCII and cannot contain periods, parentheses, or backslashes."
            )

        # Restrict field names to characters that can be represented safely here.
        if any((not " " <= char <= "~" or char in ".()\\" for char in field_name)):
            raise ValueError(
                "'field_name' must be non-empty printable ASCII and cannot contain periods, parentheses, or backslashes."
            )
        # Off is reserved for the unselected appearance.
        if option_value == "Off":
            raise ValueError(
                "'option_value' must be non-empty, use only ASCII letters, digits, hyphens, or underscores, and cannot be 'Off'."
            )

        # Option values become PDF names and must use the supported characters.
        if not re.fullmatch("[A-Za-z0-9_-]+", option_value):
            raise ValueError(
                "'option_value' must be non-empty, use only ASCII letters, digits, hyphens, or underscores, and cannot be 'Off'."
            )
        if size <= 0:
            raise ValueError("'size' must be greater than zero.")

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
        self.__background_color: Color = background_color or X11Color.WHITE
        self.__border_color: Color = border_color
        self.__default_value: bool = default_value
        self.__field_name: str = field_name
        self.__mark_color: Color = mark_color
        self.__option_value: name = name(option_value)
        self.__size: int = size
        self.__value: bool = value

    #
    # PRIVATE
    #

    def __build_appearance(self, selected: bool) -> stream:
        """Build the normal appearance stream for the selected or unselected state."""
        center: float = self.__size / 2
        outline_width: float = min(1.0, self.__size / 8)
        commands: str = (
            f"q\n{RadioButton.__format_color(self.__background_color)} rg\n"
            f"{RadioButton.__format_color(self.__border_color)} RG\n"
            f"{outline_width:.6f} w\n"
            f"{RadioButton.__circle_path(center=center, radius=center - outline_width)} B\n"
        )
        if selected:
            commands += (
                f"{RadioButton.__format_color(self.__mark_color)} rg\n"
                f"{RadioButton.__circle_path(center=center, radius=center * 0.48)} f\n"
            )
        return stream(
            {
                name("BBox"): [0, 0, self.__size, self.__size],
                name("DecodedBytes"): (commands + "Q\n").encode("ascii"),
                name("Resources"): {},
                name("Subtype"): name("Form"),
                name("Type"): name("XObject"),
            }
        )

    @staticmethod
    def __circle_path(center: float, radius: float) -> str:
        """Return PDF path commands approximating a circle with cubic Bézier curves."""
        # Cubic Bézier approximation using four quarter circles.
        low: float = center - radius
        high: float = center + radius
        tangent: float = radius * 0.5522847498
        start: float = center - tangent
        end: float = center + tangent
        return (
            f"{high:.6f} {center:.6f} m\n"
            f"{high:.6f} {end:.6f} {end:.6f} {high:.6f} {center:.6f} {high:.6f} c\n"
            f"{start:.6f} {high:.6f} {low:.6f} {end:.6f} {low:.6f} {center:.6f} c\n"
            f"{low:.6f} {start:.6f} {start:.6f} {low:.6f} {center:.6f} {low:.6f} c\n"
            f"{end:.6f} {low:.6f} {high:.6f} {start:.6f} {high:.6f} {center:.6f} c h"
        )

    @staticmethod
    def __format_color(color: Color) -> str:
        """Return the normalized RGB operands for a PDF color operator."""
        rgb = color.to_rgb_color()
        return f"{rgb.get_red() / 255:.6f} {rgb.get_green() / 255:.6f} {rgb.get_blue() / 255:.6f}"

    def __get_group(self, page: Page) -> typing.Dict[str, typing.Any]:
        """Find the existing radio group or register a new group in the AcroForm."""
        document = page.get_document()
        if document is None:
            raise ValueError(
                "Append the page to a document before placing a radio button."
            )
        catalog = document["Trailer"]["Root"]
        acroform = catalog.setdefault(name("AcroForm"), {})
        fields = acroform.setdefault(name("Fields"), [])
        radio_flag: int = 1 << 15
        for field in fields:
            if field.get("T") != self.__field_name:
                continue
            # An existing field with this name must be a button field.
            if field.get("FT") != "Btn":
                raise ValueError(f"{self.__field_name!r} is not a radio group.")

            # The radio flag distinguishes radio groups from checkboxes.
            if not field.get("Ff", 0) & radio_flag:
                raise ValueError(f"{self.__field_name!r} is not a radio group.")

            # A push button cannot be used as a radio group.
            if field.get("Ff", 0) & 1 << 16:
                raise ValueError(f"{self.__field_name!r} is not a radio group.")

            # The group must have a list of child widgets.
            if not isinstance(field.get("Kids"), list):
                raise ValueError(f"{self.__field_name!r} is not a radio group.")
            return field

        group: typing.Dict[str, typing.Any] = {
            name("DV"): name("Off"),
            name("FT"): name("Btn"),
            name("Ff"): radio_flag | (1 << 14),  # Radio and NoToggleToOff
            name("Kids"): [],
            name("T"): self.__field_name,
            name("V"): name("Off"),
        }
        fields.append(group)
        return group

    #
    # PUBLIC
    #

    def get_size(
        self, available_space: typing.Tuple[int, int]
    ) -> typing.Tuple[int, int]:
        """Return the size of the widget plus padding, in points.

        :param available_space: Available (width, height) in points.
        :return: Element (width, height) in points.
        """
        return (
            self.__size + self.get_padding_left() + self.get_padding_right(),
            self.__size + self.get_padding_bottom() + self.get_padding_top(),
        )

    def paint(
        self, available_space: typing.Tuple[int, int, int, int], page: Page
    ) -> None:
        """Place the widget and register it with the document's radio group.

        :param available_space: Placement box as (x, y, width, height), in points.
        :param page: Page to update.
        :raises ValueError: If the page has no document or the option conflicts
            with an existing field, option, selection or reset value.
        """
        group = self.__get_group(page=page)

        # Each option needs a distinct appearance state within its group.
        if any(self.__option_value in kid["AP"]["N"] for kid in group["Kids"]):
            raise ValueError(f"Duplicate radio option {self.__option_value!r}.")
        # Setting the current value cannot override another selected option.
        if self.__value and group["V"] != "Off":
            raise ValueError("A radio group can have only one initial selection.")
        # The reset value is independent of the current selection.
        if self.__default_value and group["DV"] != "Off":
            raise ValueError("A radio group can have only one reset selection.")

        x, y, available_width, available_height = available_space
        width, height = self.get_size(
            available_space=(available_width, available_height)
        )
        if self.get_horizontal_alignment() == LayoutElement.HorizontalAlignment.MIDDLE:
            x += (available_width - width) // 2
        elif self.get_horizontal_alignment() == LayoutElement.HorizontalAlignment.RIGHT:
            x += available_width - width
        if self.get_vertical_alignment() == LayoutElement.VerticalAlignment.MIDDLE:
            y += (available_height - height) // 2
        elif self.get_vertical_alignment() == LayoutElement.VerticalAlignment.TOP:
            y += available_height - height

        widget_x: int = x + self.get_padding_left()
        widget_y: int = y + self.get_padding_bottom()
        widget: typing.Dict[str, typing.Any] = {
            name("AP"): {
                name("N"): {
                    name("Off"): self.__build_appearance(selected=False),
                    self.__option_value: self.__build_appearance(selected=True),
                }
            },
            name("AS"): self.__option_value if self.__value else name("Off"),
            name("F"): 4,  # Print annotation
            name("P"): page,
            name("Parent"): group,
            name("Rect"): [
                widget_x,
                widget_y,
                widget_x + self.__size,
                widget_y + self.__size,
            ],
            name("Subtype"): name("Widget"),
            name("Type"): name("Annot"),
        }
        if self.__value:
            group[name("V")] = self.__option_value
        if self.__default_value:
            group[name("DV")] = self.__option_value
        group["Kids"].append(widget)
        page.setdefault(name("Annots"), []).append(widget)
        self._paint_background_and_borders(page=page, rectangle=(x, y, width, height))
        self._LayoutElement__previous_paint_box = (x, y, width, height)

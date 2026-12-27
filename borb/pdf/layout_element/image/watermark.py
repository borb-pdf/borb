#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Rotated text rendered as a watermark image without reserving layout space."""

from __future__ import annotations

import typing

from borb.pdf.color.x11_color import X11Color
from borb.pdf.layout_element.layout_element import LayoutElement

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.color.rgb_color import RGBColor
    from borb.pdf.page import Page


class Watermark(LayoutElement):
    """Rotated text rendered as a watermark image without reserving layout space."""

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        text: str,
        angle_in_degrees: int = 45,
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
        font_color: Color = X11Color.RED,
        font_size: int = 24,
        horizontal_alignment: LayoutElement.HorizontalAlignment = LayoutElement.HorizontalAlignment.LEFT,
        margin_bottom: int = 0,
        margin_left: int = 0,
        margin_right: int = 0,
        margin_top: int = 0,
        padding_bottom: int = 0,
        padding_left: int = 0,
        padding_right: int = 0,
        padding_top: int = 0,
        transparency: float = 0.6,
        vertical_alignment: LayoutElement.VerticalAlignment = LayoutElement.VerticalAlignment.TOP,
    ):
        """Configure the text and appearance of a page watermark.

        The background, border, alignment, margin, and padding arguments are
        currently unused. The transparency value is stored, but rendering uses
        the image generator's default.

        :param text: Text to display.
        :param angle_in_degrees: Rotation of the text, in degrees.
        :param font_color: Color of the text.
        :param font_size: Font size passed to the image generator.
        :param transparency: Requested transparency as a fraction.
        """
        self.__angle_in_degrees: int = angle_in_degrees
        self.__font_color: Color = font_color
        self.__font_size: int = font_size
        self.__text: str = text
        self.__transparency: float = transparency

        # call super
        super().__init__()

    #
    # PRIVATE
    #

    @staticmethod
    def __get_pil_image(
        text: str,
        angle_in_degrees: int = 0,
        font_color: Color = X11Color.BLACK,
        font_size: int = 20,
        height: int = 100,
        transparency: float = 0.6,
        width: int = 100,
    ):
        from PIL import Image, ImageDraw, ImageFont  # type: ignore[import-not-found]

        # Create a fully transparent image (RGBA)
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0))

        # Prepare drawing context
        draw = ImageDraw.Draw(img)

        # Load a font (fallback-safe)
        try:
            font = ImageFont.truetype("DejaVuSans.ttf", size=font_size)
        except IOError:
            font = ImageFont.load_default()  # type: ignore[assignment]

        # Measure text size
        text_bbox = draw.textbbox((0, 0), text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]

        # Center the text
        x = (width - text_width) // 2
        y = (height - text_height) // 2

        # Draw black text (fully opaque)
        rgb_font_color: RGBColor = font_color.to_rgb_color()
        draw.text(
            (x, y),
            text,
            fill=(
                rgb_font_color.get_red(),
                rgb_font_color.get_green(),
                rgb_font_color.get_blue(),
                255 - int(255 * transparency),
            ),
            font=font,
        )

        # Rotate around center, preserve alpha
        if angle_in_degrees != 0:
            img = img.rotate(
                angle=angle_in_degrees,
                resample=Image.BICUBIC,  # type: ignore[attr-defined]
                expand=False,
                center=(width // 2, height // 2),
            )

        # return
        return img

    #
    # PUBLIC
    #

    def get_size(
        self, available_space: typing.Tuple[int, int]
    ) -> typing.Tuple[int, int]:
        """Return (0, 0) so the watermark reserves no layout space.

        :param available_space: Available (width, height) in points.
        :return: Element (width, height) in points.
        """
        return 0, 0

    def paint(
        self, available_space: typing.Tuple[int, int, int, int], page: Page
    ) -> None:
        """Draw the watermark relative to the page, without reserving layout space.

        :param available_space: Placement box as (x, y, width, height), in points.
        :param page: Page to update.
        """
        # useful constant(s)
        x: int = page.get_size()[0] // 10
        y: int = page.get_size()[1] // 10
        w: int = page.get_size()[0] - 2 * (page.get_size()[0] // 10)
        h: int = page.get_size()[1] - 2 * (page.get_size()[1] // 10)

        # generate the image to draw
        from borb.pdf.layout_element.image.image import Image

        img_to_draw = Image(
            bytes_path_pil_image_or_url=self.__get_pil_image(
                text=self.__text,
                angle_in_degrees=self.__angle_in_degrees,
                font_color=self.__font_color,
                font_size=self.__font_size,
                height=min(w, h),
                width=min(w, h),
            ),
            horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
            size=(min(w, h), min(w, h)),
        )

        # draw
        img_to_draw.paint(
            available_space=(x, y, w, h),
            page=page,
        )

        # hack
        self._LayoutElement__previous_paint_box = (0, 0, 0, 0)

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Render mathematical expressions as high-resolution images with Matplotlib."""

from __future__ import annotations

import io
import math
import typing

from borb.pdf.color.x11_color import X11Color
from borb.pdf.layout_element.image.image import Image
from borb.pdf.layout_element.layout_element import LayoutElement

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.color.rgb_color import RGBColor


class Equation(Image):
    """Lay out a mathematical expression and embed it losslessly."""

    __LAYOUT_DPI: typing.ClassVar[int] = 600
    __OUTPUT_PPI: typing.ClassVar[int] = 300

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        latex_syntax: str,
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
        font_color: Color = X11Color.BLACK,
        font_size: int = 12,
        horizontal_alignment: LayoutElement.HorizontalAlignment = LayoutElement.HorizontalAlignment.LEFT,
        margin_bottom: int = 0,
        margin_left: int = 0,
        margin_right: int = 0,
        margin_top: int = 0,
        padding_bottom: int = 0,
        padding_left: int = 0,
        padding_right: int = 0,
        padding_top: int = 0,
        size: typing.Optional[typing.Tuple[int, int]] = None,
        vertical_alignment: LayoutElement.VerticalAlignment = LayoutElement.VerticalAlignment.TOP,
    ):
        """Render a LaTeX-style expression as a high-resolution image.

        Increase bitmap resolution without increasing its size on the PDF page.

        :param latex_syntax: A LaTeX string representing the mathematical equation to render.
        :param background_color: Optional color for the background of the image. Default is None.
        :param border_color: Optional color for the border surrounding the image. Default is None.
        :param border_dash_pattern: A list defining the dash pattern for the border. Default is an empty list (solid border).
        :param border_dash_phase: The phase offset for the dash pattern. Default is 0.
        :param border_radius_bottom_left: Radius of the bottom left border of the element.
        :param border_radius_bottom_right: Radius of the bottom right border of the element.
        :param border_radius_top_left: Radius of the top left border of the element.
        :param border_radius_top_right: Radius of the top right border of the element.
        :param border_width_bottom: Width of the border at the bottom of the image. Default is 0 (no border).
        :param border_width_left: Width of the border on the left side of the image. Default is 0 (no border).
        :param border_width_right: Width of the border on the right side of the image. Default is 0 (no border).
        :param border_width_top: Width of the border at the top of the image. Default is 0 (no border).
        :param font_color: Color of the text (equation). Default is black (X11Color.BLACK).
        :param font_size: Size of the font used to render the equation. Default is 12.
        :param horizontal_alignment: Horizontal alignment of the equation within the image. Default is `LEFT`.
        :param margin_bottom: Bottom margin for spacing around the image. Default is 0.
        :param margin_left: Left margin for spacing around the image. Default is 0.
        :param margin_right: Right margin for spacing around the image. Default is 0.
        :param margin_top: Top margin for spacing around the image. Default is 0.
        :param padding_bottom: Padding at the bottom of the image. Default is 0.
        :param padding_left: Padding on the left side of the image. Default is 0.
        :param padding_right: Padding on the right side of the image. Default is 0.
        :param padding_top: Padding at the top of the image. Default is 0.
        :param size: Image width and height in PDF points. If omitted, use the natural layout size of the expression.
        :param vertical_alignment: Vertical alignment of the equation within the image. Default is `TOP`.
        """
        image_bytes, layout_size = self.__render_image(
            background_color=background_color or X11Color.WHITE,
            font_color=font_color,
            font_size=int((font_size - 2.5) / 7.7),
            latex_syntax=latex_syntax,
            size=size,
        )
        super().__init__(
            background_color=background_color,
            bytes_path_pil_image_or_url=image_bytes,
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
            size=layout_size,
            vertical_alignment=vertical_alignment,
        )

    #
    # PRIVATE
    #

    @staticmethod
    def __render_image(
        background_color: Color,
        font_color: Color,
        font_size: int,
        latex_syntax: str,
        size: typing.Optional[typing.Tuple[int, int]],
    ) -> typing.Tuple[bytes, typing.Tuple[int, int]]:
        """Return a lossless PNG and its independent layout size in PDF points."""
        try:
            from matplotlib.backends.backend_agg import (  # type: ignore[import-not-found,import-untyped]
                FigureCanvasAgg,
            )
            from matplotlib.figure import Figure  # type: ignore[import-not-found,import-untyped]
        except ImportError as error:
            raise ImportError(
                "Rendering equations requires 'matplotlib'. Install it with 'pip install matplotlib'."
            ) from error

        foreground: RGBColor = font_color.to_rgb_color()
        background: RGBColor = background_color.to_rgb_color()
        figure = Figure(dpi=Equation.__LAYOUT_DPI, figsize=(1, 1))
        canvas = FigureCanvasAgg(figure)
        figure.text(
            color=(
                foreground.get_red() / 255,
                foreground.get_green() / 255,
                foreground.get_blue() / 255,
            ),
            fontsize=font_size,
            s=f"${latex_syntax}$",
            x=0,
            y=0,
        )

        # Measure at the historical DPI to preserve the default PDF dimensions.
        canvas.draw()
        bounds = figure.get_tightbbox(canvas.get_renderer())
        if size is None:
            size = (
                max(1, int(bounds.width * Equation.__LAYOUT_DPI)),
                max(1, int(bounds.height * Equation.__LAYOUT_DPI)),
            )

        # Select the bitmap resolution from its final size on the PDF page.
        dpi = max(
            Equation.__LAYOUT_DPI,
            math.ceil(
                Equation.__OUTPUT_PPI
                * max(size[0] / bounds.width, size[1] / bounds.height)
                / 72
            ),
        )
        with io.BytesIO() as buffer:
            # Agg outputs RGBA PNG, which Image embeds with FlateDecode.
            figure.savefig(
                buffer,
                bbox_inches=bounds,
                dpi=dpi,
                facecolor=(
                    background.get_red() / 255,
                    background.get_green() / 255,
                    background.get_blue() / 255,
                ),
                format="png",
                transparent=False,
            )
            return buffer.getvalue(), size

    #
    # PUBLIC
    #

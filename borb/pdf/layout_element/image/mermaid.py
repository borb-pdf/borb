#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Render Mermaid diagrams locally as high-resolution images."""

from __future__ import annotations

import io
import typing

from borb.pdf.layout_element.image.image import Image
from borb.pdf.layout_element.layout_element import LayoutElement

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color


class Mermaid(Image):
    """Embed a Mermaid diagram rendered locally using the optional MermaidX package."""

    __RENDER_SCALE: typing.ClassVar[int] = 2

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        mermaid_syntax: str,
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
        size: typing.Optional[typing.Tuple[int, int]] = None,
        vertical_alignment: LayoutElement.VerticalAlignment = LayoutElement.VerticalAlignment.TOP,
    ):
        """Render a Mermaid diagram and place it as an image.

        Requires MermaidX and Pillow (pip install mermaidx Pillow).
        Rendering uses the local Mermaid JavaScript engine, not an online API.

        :param mermaid_syntax: Mermaid diagram source, without Markdown fences.
        :param background_color: Optional background color.
        :param border_color: Optional border color.
        :param border_dash_pattern: Optional border dash pattern.
        :param border_dash_phase: Border dash phase.
        :param border_radius_bottom_left: Bottom left border radius.
        :param border_radius_bottom_right: Bottom right border radius.
        :param border_radius_top_left: Top left border radius.
        :param border_radius_top_right: Top right border radius.
        :param border_width_bottom: Bottom border width.
        :param border_width_left: Left border width.
        :param border_width_right: Right border width.
        :param border_width_top: Top border width.
        :param horizontal_alignment: Horizontal alignment.
        :param margin_bottom: Bottom margin.
        :param margin_left: Left margin.
        :param margin_right: Right margin.
        :param margin_top: Top margin.
        :param padding_bottom: Bottom padding.
        :param padding_left: Left padding.
        :param padding_right: Right padding.
        :param padding_top: Top padding.
        :param size: Image size in PDF points. If omitted, use the natural rendered size.
        :param vertical_alignment: Vertical alignment.
        """
        image_bytes, layout_size = self.__render_image(mermaid_syntax, size)
        super().__init__(
            bytes_path_pil_image_or_url=image_bytes,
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
            size=layout_size,
            vertical_alignment=vertical_alignment,
        )

    #
    # PRIVATE
    #

    @staticmethod
    def __render_image(
        mermaid_syntax: str, size: typing.Optional[typing.Tuple[int, int]]
    ) -> typing.Tuple[bytes, typing.Tuple[int, int]]:
        if not mermaid_syntax.strip():
            raise ValueError("A Mermaid diagram must not be empty.")

        try:
            import mermaidx  # type: ignore[import-not-found, import-untyped]
            import PIL.Image  # type: ignore[import-not-found]
        except ImportError as error:
            raise ImportError(
                "Rendering Mermaid diagrams requires 'mermaidx' and 'Pillow'. "
                "Install them with 'pip install mermaidx Pillow'."
            ) from error

        # Render the diagram locally with a transparent background.
        image_bytes: bytes = mermaidx.render(mermaid_syntax).png(
            scale=Mermaid.__RENDER_SCALE
        )

        # Keep the twofold bitmap resolution separate from PDF layout size.
        with PIL.Image.open(io.BytesIO(image_bytes)) as image:
            if size is None:
                size = (
                    max(1, round(image.width / Mermaid.__RENDER_SCALE)),
                    max(1, round(image.height / Mermaid.__RENDER_SCALE)),
                )
            # Preserve transparency (Image embeds RGBA images losslessly).
            with io.BytesIO() as buffer:
                image.convert("RGBA").save(buffer, format="PNG")
                return buffer.getvalue(), size

    #
    # PUBLIC
    #

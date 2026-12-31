#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Styled run of text that links to a URL."""

from __future__ import annotations

import typing

from borb.pdf.color.x11_color import X11Color
from borb.pdf.layout_element.annotation.remote_go_to_annotation import (
    RemoteGoToAnnotation,
)
from borb.pdf.layout_element.layout_element import LayoutElement
from borb.pdf.layout_element.text.chunk import Chunk
from borb.pdf.primitives import hexstr

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.font.font import Font
    from borb.pdf.page import Page


class ChunkWithURL(Chunk):
    """Styled run of text with a clickable link to a URL."""

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        text: str,
        url: str,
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
        character_spacing: float = 0,
        font: typing.Optional[typing.Union[Font, str]] = None,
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
        vertical_alignment: LayoutElement.VerticalAlignment = LayoutElement.VerticalAlignment.TOP,
        word_spacing: float = 0,
    ) -> None:
        """Initialize a text chunk with a URL.

        All other arguments are identical to those accepted by Chunk.

        :param text: The text content of the chunk.
        :param url: The destination URL of the link.
        """
        super().__init__(
            text=text,
            character_spacing=character_spacing,
            font=font,
            font_color=font_color,
            font_size=font_size,
            word_spacing=word_spacing,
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
            background_color=background_color,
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

        self.__url: str = url

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_url(self) -> str:
        """Return the destination URL of this chunk."""
        return self.__url

    def paint(
        self, available_space: typing.Tuple[int, int, int, int], page: Page
    ) -> None:
        """Draw the chunk and add a link annotation over its painted rectangle.

        :param available_space: Placement box as (x, y, width, height), in points.
        :param page: Page to update.
        """
        super().paint(available_space=available_space, page=page)

        paint_box = self.get_previous_paint_box()
        assert paint_box is not None
        x, y, w, h = paint_box
        if w <= 0 or h <= 0:
            return

        # URI actions use ASCII strings. Preserve existing escaped URL components,
        # and percent-encode non-ASCII characters if an IRI was supplied.
        uri = "".join(
            c if c.isascii() else "".join(f"%{b:02X}" for b in c.encode("utf-8"))
            for c in self.__url
        )

        # Use a hexadecimal PDF string when literal-string delimiters or control
        # characters could otherwise change the URI when written or read.
        if any(c in "()\\" or ord(c) < 32 or ord(c) == 127 for c in uri):
            uri = hexstr(uri.encode("ascii").hex())

        RemoteGoToAnnotation(uri=uri, size=(w, h)).paint(
            available_space=(x, y, w, h), page=page
        )

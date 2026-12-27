#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Inspect character usage by font on a PDF page."""

from __future__ import annotations

import typing

from borb.pdf.font.subsetting.font_usage_pipe import FontUsagePipe

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page


class FontUsage:
    """Provide page-level access to the font usage collector."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    @staticmethod
    def get_chars_by_font_id(
        page: Page,
    ) -> typing.Dict[int, typing.List[str]]:
        """Return sorted, unique characters keyed by font object identity.

        :param page: Page whose content stream is inspected.
        :return: Map from Python font object IDs to character lists.
        """
        pipe = FontUsagePipe()
        pipe.process(what=page)
        return pipe.get_chars_by_font_id()

    @staticmethod
    def get_glyph_ids_by_font_id(
        page: Page,
    ) -> typing.Dict[int, typing.Optional[typing.List[int]]]:
        """Return sorted, unique glyph IDs keyed by font object identity.

        The collector reports None for fonts whose glyph usage is incomplete.

        :param page: Page whose content stream is inspected.
        :return: Map from Python font object IDs to glyph ID lists or None.
        """
        pipe = FontUsagePipe()
        pipe.process(what=page)
        return pipe.get_glyph_ids_by_font_id()

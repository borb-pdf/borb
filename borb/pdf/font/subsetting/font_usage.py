#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Inspect character usage by font on a PDF page."""

import typing

from borb.pdf.font.font import Font
from borb.pdf.font.subsetting.font_usage_pipe import FontUsagePipe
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
        """Return each observed font with its sorted, unique characters.

        Return fonts in first-use order, grouped by object identity. Only
        include text operands that reach the collector. The characters come
        from the parsed operands; they are not glyph IDs.

        :param page: Page whose finished content stream is inspected.
        :return: Pairs of font objects and their sorted character lists.
        """
        pipe = FontUsagePipe()
        pipe.process_page(page=page)
        return pipe.get_chars_by_font_id()

    @staticmethod
    def get_glyph_ids_by_font_id(page: Page) -> typing.Dict[int, typing.List[int]]:
        pipe = FontUsagePipe()
        pipe.process_page(page=page)
        return pipe.get_glyph_ids_by_font_id()

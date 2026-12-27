#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Arrange elements in three columns per page."""

from __future__ import annotations

import typing

from borb.pdf.page_layout.multi_column_layout import MultiColumnLayout

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page


class ThreeColumnLayout(MultiColumnLayout):
    """Arrange elements in three columns per page."""

    #
    # CONSTRUCTOR
    #
    def __init__(
        self,
        page: Page,
        margin_bottom: typing.Optional[int] = None,
        margin_left: typing.Optional[int] = None,
        margin_right: typing.Optional[int] = None,
        margin_top: typing.Optional[int] = None,
    ):
        """Initialize a three-column layout on the supplied page.

        :param page: Initial page.
        :param margin_bottom: Bottom margin in points; defaults to 10% of page height.
        :param margin_left: Left margin in points; defaults to 10% of page width.
        :param margin_right: Right margin in points; defaults to 10% of page width.
        :param margin_top: Top margin in points; defaults to 10% of page height.
        """
        super().__init__(
            number_of_columns=3,
            page=page,
            margin_top=margin_top,
            margin_bottom=margin_bottom,
            margin_left=margin_left,
            margin_right=margin_right,
        )

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define the base event type for PDF content processing."""

from __future__ import annotations

import typing

if typing.TYPE_CHECKING:
    from borb.pdf.document import Document
    from borb.pdf.page import Page


class Event:
    """Base class for events associated with a PDF page."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_document(self) -> Document:
        """Return the document that owns the event page.

        :raises AssertionError: If the page has no owning document.
        """
        document: typing.Optional[Document] = self.get_page().get_document()
        assert document is not None
        return document

    def get_page(self) -> Page:
        """Return the event page.

        The base implementation returns None; concrete events supply a page.
        """
        return None  # type: ignore[return-value]

    def get_page_nr(self) -> int:
        """Return the zero-based index of the event page, or -1 if it is not found."""
        page: Page = self.get_page()
        document: Document = self.get_document()
        return next(
            iter(
                [
                    i
                    for i in range(0, document.get_number_of_pages())
                    if document.get_page(i) is page
                ]
            ),
            -1,
        )

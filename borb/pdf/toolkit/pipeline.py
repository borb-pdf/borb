#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Run PDF pages through a sequence of event-processing components."""

import typing

from borb.pdf.document import Document
from borb.pdf.page import Page
from borb.pdf.toolkit.pipe import Pipe


class Pipeline:
    """Sequence of pipes that process PDF page content and collect results."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, pipes: typing.List[Pipe]):
        """Link adjacent pipes in the order supplied."""
        super().__init__()
        self.__pipes: typing.List[Pipe] = pipes
        for i in range(0, len(self.__pipes) - 1):
            self.__pipes[i].set_next(self.__pipes[i + 1])

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def process(self, document_or_page: typing.Union[Document, Page]):
        """Process a PDF document or page through the configured source.

        Send an end-page event after each page. Return the final sink output,
        or None if there is no initial Source or final Sink.

        :param document_or_page: Document or individual page to process.
        """
        if len(self.__pipes) == 0:
            return None

        from borb.pdf.toolkit.source.operator.source import Source

        source: typing.Optional[Source] = None
        if isinstance(self.__pipes[0], Source):
            source = self.__pipes[0]
        if source is None:
            return

        # IF document_or_page is a Document
        # THEN iterate over all Page object(s) in the Document
        from borb.pdf.toolkit.source.event.end_page_event import EndPageEvent

        if isinstance(document_or_page, Document):
            for i in range(0, document_or_page.get_number_of_pages()):
                page: Page = document_or_page.get_page(i)
                source.process_page(page=page)
                source.process(EndPageEvent(page=page))

        # IF document_or_page is a Page
        # THEN process the Page
        if isinstance(document_or_page, Page):
            source.process_page(page=document_or_page)
            source.process(EndPageEvent(page=document_or_page))

        # IF the final element in the Pipe is a sink
        # THEN get its output
        from borb.pdf.toolkit.sink.sink import Sink

        if isinstance(self.__pipes[-1], Sink):
            return self.__pipes[-1].get_output()

        # default
        return None

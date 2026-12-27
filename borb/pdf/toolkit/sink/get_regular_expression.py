#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Find regular-expression matches in reconstructed page text."""

from __future__ import annotations

import collections
import typing

from borb.pdf.page_size import PageSize
from borb.pdf.toolkit.sink.sink import Sink
from borb.pdf.toolkit.source.event.text_event import TextEvent

if typing.TYPE_CHECKING:
    from borb.pdf.toolkit.event import Event
    import re

MatchType = collections.namedtuple(
    "MatchType", ["bounding_boxes", "font_color", "font_size", "font", "re_match"]
)


class GetRegularExpression(Sink):
    """Find regular-expression matches in reconstructed page text."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, pattern: typing.Union[str, re.Pattern]):
        """Set the pattern used to find matches.

        :param pattern: The regular expression pattern used for text extraction. Can
            be a compiled `re.Pattern` or a string that will be compiled.
        """
        super().__init__()
        self.__events_per_page: typing.Dict[int, typing.List[TextEvent]] = {}
        self.__matches_per_page: typing.Dict[int, typing.List[MatchType]] = {}
        import re

        self.__pattern: re.Pattern = (
            pattern if isinstance(pattern, re.Pattern) else re.compile(pattern)
        )

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_output(self) -> typing.Any:
        """Return match records keyed by zero-based page index."""
        return self.__matches_per_page

    def process(self, event: Event) -> None:
        """Accumulate nonblank text and recompute the matches for its page."""
        if not isinstance(event, TextEvent):
            return

        if len(event.get_text().strip()) == 0:
            return

        page_nr: int = event.get_page_nr()
        self.__events_per_page[page_nr] = self.__events_per_page.get(page_nr, []) + [
            event
        ]

        # define sort function
        def __indo_european_reading_order(e: TextEvent) -> int:
            y_upside_down: int = int(PageSize.A4_PORTRAIT[1] - e.get_y())
            # y_upside_down = y_upside_down - (y_upside_down % 12)
            return int(y_upside_down * PageSize.A4_PORTRAIT[1] + e.get_x())

        # sort
        self.__events_per_page[page_nr] = sorted(
            self.__events_per_page[page_nr],
            key=__indo_european_reading_order,
        )

        # IF there are no events
        # THEN return
        if len(self.__events_per_page[page_nr]) == 0:
            return

        # get text
        prev_x: float = self.__events_per_page[page_nr][0].get_x()
        prev_y: float = self.__events_per_page[page_nr][0].get_y()
        text: str = ""
        text_length_after_event: typing.Dict[TextEvent, int] = {}
        for e in self.__events_per_page[page_nr]:

            # IF the difference in y-coordinate is too large
            # THEN add a <newline>
            y: float = e.get_y()
            if abs(prev_y - y) > e.get_height() // 2:
                text += "\n"
                prev_y = y
                prev_x = e.get_x()

            # IF the difference in x-coordinate is too large
            # THEN add a <space>
            x: float = e.get_x()
            if abs(prev_x - x) > (0.250 * e.get_font_size()):
                text += " "

            # add text
            text += e.get_text() or ""
            text_length_after_event[e] = len(text)

            # calculate prev_x
            prev_x = e.get_x() + e.get_width()

        # get matches
        import re

        self.__matches_per_page[page_nr] = []
        for m in re.finditer(self.__pattern, text):
            event_start_index = len(
                [k for k, v in text_length_after_event.items() if v <= m.start()]
            )
            event_stop_index = len(
                [k for k, v in text_length_after_event.items() if v < m.end()]
            )

            # add match
            events: typing.List[TextEvent] = self.__events_per_page[page_nr][
                event_start_index:event_stop_index
            ]
            self.__matches_per_page[page_nr] += [
                MatchType(
                    bounding_boxes=[
                        (e.get_x(), e.get_y(), e.get_width(), e.get_height())
                        for e in events
                    ],
                    font_color=events[0].get_font_color(),
                    font_size=events[0].get_font_size(),
                    font=events[0].get_font(),
                    re_match=m,
                )
            ]

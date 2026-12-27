#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Find regular-expression matches and their page rectangles."""

from __future__ import annotations

import re
import typing

from borb.pdf.page_size import PageSize
from borb.pdf.toolkit.sink.sink import Sink
from borb.pdf.toolkit.source.event.text_event import TextEvent

if typing.TYPE_CHECKING:
    from borb.pdf.toolkit.event import Event

# define a Rectangle
RectangleType = typing.Tuple[float, float, float, float]


class Match:
    """Regular-expression match with page rectangle metadata."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, inner_match: re.Match, rectangles: typing.List[RectangleType]):
        """Store a regular-expression match and its page rectangles."""
        self.__inner_match: re.Match = inner_match
        self.__rectangles: typing.List[RectangleType] = rectangles

    #
    # PRIVATE
    #

    def __getitem__(
        self, key: typing.Union[int, slice]
    ) -> typing.Union[typing.AnyStr, typing.Tuple[typing.AnyStr, ...]]:
        """Support `match[i]` and `match[i:j]` indexing, mirroring `re.Match`."""
        return self.__inner_match[key]  # type: ignore[index]

    #
    # PUBLIC
    #

    def end(self, group: typing.Union[int, str] = 0) -> int:
        """Return the ending position of the match or subgroup."""
        return self.__inner_match.end(group)

    @property
    def endpos(self) -> int:
        """The index in the string where the search ended."""
        return self.__inner_match.endpos

    def expand(self, template: str) -> str:
        """Expand a replacement template using the match groups."""
        return self.__inner_match.expand(template)

    def group(self, *groups: typing.Union[int, str]) -> typing.AnyStr:  # type: ignore[type-var]
        """
        Return one or more subgroups of the match.

        With a single argument, return the corresponding group.
        With multiple arguments, return a tuple of groups.
        """
        return self.__inner_match.group(*groups)  # type: ignore[return-value]

    def groupdict(
        self, default: typing.Optional[typing.AnyStr] = None
    ) -> typing.Dict[str, typing.AnyStr]:
        """Return a dictionary containing all the named subgroups of the match."""
        return self.__inner_match.groupdict(default)  # type: ignore[arg-type]

    def groups(
        self, default: typing.Optional[typing.AnyStr] = None
    ) -> typing.Tuple[typing.AnyStr, ...]:
        """Return a tuple containing all the subgroups of the match."""
        return self.__inner_match.groups(default)  # type: ignore[arg-type]

    @property
    def lastgroup(self) -> typing.Optional[str]:
        """The name of the last matched capturing group, or None."""
        return self.__inner_match.lastgroup

    @property
    def lastindex(self) -> typing.Optional[int]:
        """The index of the last matched capturing group, or None."""
        return self.__inner_match.lastindex

    @property
    def pos(self) -> int:
        """The index in the string where the search started."""
        return self.__inner_match.pos

    @property
    def re(self) -> re.Pattern[str]:
        """The compiled regular expression object."""
        return self.__inner_match.re

    @property
    def rectangles(self) -> typing.List[RectangleType]:
        """Rectangle metadata associated with this match."""
        return self.__rectangles

    def span(self, group: typing.Union[int, str] = 0) -> typing.Tuple[int, int]:
        """Return a `(start, end)` tuple for the match or subgroup."""
        return self.__inner_match.span(group)

    def start(self, group: typing.Union[int, str] = 0) -> int:
        """Return the starting position of the match or subgroup."""
        return self.__inner_match.start(group)

    @property
    def string(self) -> str:
        """The string passed to `re.Pattern.search` or `match`."""
        return self.__inner_match.string


class Regex(Sink):
    """Find regular-expression matches and their page rectangles."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, pattern: typing.Union[str, re.Pattern]):
        """Compile the pattern used to find matches."""
        super().__init__()
        self.__events_per_page: typing.Dict[int, typing.List[TextEvent]] = {}  # type: ignore[annotation-unchecked]
        self.__pattern = re.compile(pattern) if isinstance(pattern, str) else pattern
        self.__text_per_page: typing.Dict[int, str] = {}  # type: ignore[annotation-unchecked]
        self.__rectangles_per_page: typing.Dict[int, typing.List[Match]] = {}

    #
    # PRIVATE
    #

    @staticmethod
    def __indo_european_reading_order(e: TextEvent) -> int:
        y_upside_down: int = int(PageSize.A4_PORTRAIT[1] - e.get_y())
        return int(y_upside_down * PageSize.A4_PORTRAIT[1] + e.get_x())

    @staticmethod
    def __split_event_into_rectangles(e: TextEvent) -> typing.List[RectangleType]:
        out: typing.List[RectangleType] = []
        x: float = e.get_x()
        y: float = e.get_y()
        w: float = e.get_width()
        h: float = e.get_height()
        for c in e.get_text():
            cw: float = e.get_font().get_width(text=c)
            out += [(x, y, cw, h)]
            # move to the next x
            x += cw

        # return
        return out

    #
    # PUBLIC
    #

    def get_output(self) -> typing.Any:
        """Return matches with rectangle metadata keyed by zero-based page index."""
        return self.__rectangles_per_page

    def process(self, event: Event):
        """Accumulate nonblank text and recompute matches and their rectangles."""
        if not isinstance(event, TextEvent):
            return

        if len(event.get_text().strip()) == 0:
            return

        # append TextEvent
        page_nr: int = event.get_page_nr()
        self.__events_per_page[page_nr] = self.__events_per_page.get(page_nr, []) + [
            event
        ]

        # sort
        self.__events_per_page[page_nr] = sorted(
            self.__events_per_page[page_nr],
            key=Regex.__indo_european_reading_order,
        )

        # split the TextEvent into RectangleType objects
        # and keep those in sync with the characters
        # this is important to match the regex indices to the RectangleType objects
        char_rectangles: typing.List[typing.Optional[RectangleType]] = []
        text: str = ""
        for evt in self.__events_per_page[page_nr]:

            # IF we do not yet have any text (and thus rectangles)
            # THEN simply add the new text (and rectangles)
            rs: typing.List[RectangleType] = Regex.__split_event_into_rectangles(evt)
            if len(char_rectangles) == 0:
                char_rectangles += rs
                text += evt.get_text()
                continue

            # IF our previous character was a space or newline
            # THEN  we do not attempt to add in another space or newline
            #       we do not compare x-gap or y-gap
            if char_rectangles[-1] is None:
                char_rectangles += rs
                text += evt.get_text()
                continue

            # IF the y-gap is too large
            # THEN add a newline (and None to the char_rectangles)
            next_y: float = rs[0][1]  # typing: ignore[index]
            next_height: float = rs[0][3]  # typing: ignore[index]
            prev_y: float = char_rectangles[-1][1]  # typing: ignore[index]
            if abs(prev_y - next_y) > next_height // 2:
                char_rectangles += [None]
                text += "\n"
                char_rectangles += rs
                text += evt.get_text()
                continue

            # IF the x-gap is too large
            # THEN add a space (and None to the char_rectangles)
            next_left: float = rs[0][0]  # typing: ignore[index]
            next_width: float = rs[0][2]  # typing: ignore[index]
            prev_right: float = (
                char_rectangles[-1][0] + char_rectangles[-1][2]
            )  # typing: ignore[index]
            if abs(prev_right - next_left) > (0.250 * next_width / len(evt.get_text())):
                char_rectangles += [None]
                text += " "
                char_rectangles += rs
                text += evt.get_text()
                continue

            # default (append)
            char_rectangles += rs
            text += evt.get_text()

        # now apply the regex
        self.__rectangles_per_page[page_nr] = []
        for re_match in self.__pattern.finditer(text):

            # find its matching rectangles
            match_rectangles: typing.List[RectangleType] = []
            for r in char_rectangles[re_match.start() : re_match.end()]:

                # IF the rectangle is None
                # THEN skip
                if r is None:
                    continue

                # IF we don't have anything to merge with (yet)
                # THEN simply copy the (char) rectangle
                if len(match_rectangles) == 0:
                    match_rectangles += [r]
                    continue

                # IF the y-gap is too large
                # THEN don't merge rectangles
                next_y: float = r[1]  # type: ignore [no-redef]
                next_height: float = r[3]  # type: ignore [no-redef]
                prev_y: float = match_rectangles[-1][1]  # type: ignore [no-redef]
                if abs(prev_y - next_y) > next_height // 2:
                    match_rectangles += [r]
                    continue

                # default, merge
                next_right: float = r[0] + r[2]
                match_rectangles[-1] = (
                    match_rectangles[-1][0],
                    match_rectangles[-1][1],
                    (next_right - match_rectangles[-1][0]),
                    match_rectangles[-1][3],
                )

            # append
            self.__rectangles_per_page[page_nr] += [
                Match(inner_match=re_match, rectangles=match_rectangles)
            ]

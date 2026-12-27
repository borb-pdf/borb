#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""List of layout elements with alphabetic labels."""

from __future__ import annotations

import typing

from borb.pdf.layout_element.list.ordered_list import OrderedList
from borb.pdf.layout_element.text.chunk import Chunk

if typing.TYPE_CHECKING:
    from borb.pdf.layout_element.layout_element import LayoutElement


class ABCOrderedList(OrderedList):
    """List of layout elements with alphabetic labels."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __int_to_abc(value: int) -> str:
        """Convert an integer to a corresponding alphabetic label (a, b, ..., z, aa, ab, etc.).

        This function takes an integer and converts it into its alphabetic representation,
        following the pattern of Excel column labels. For example, the input 1 returns 'a',
        2 returns 'b', and 27 returns 'aa'.

        :param value: The integer to be converted.
        :return: The alphabetic representation of the integer.
        """
        result: typing.List[str] = []
        while value > 0:
            value -= 1  # Adjust for 0-based indexing
            result.append(chr(value % 26 + ord("a")))
            value //= 26
        return "".join(reversed(result))

    #
    # PUBLIC
    #

    def append_layout_element(self, layout_element: LayoutElement) -> ABCOrderedList:
        """Append an item with an alphabetic index.

        :param layout_element: Element to append.
        :return: This list, for chaining.
        """
        self._List__list_items.append(layout_element)  # type: ignore[attr-defined]

        # add Chunk as index item
        n: int = len(self._List__list_items)  # type: ignore[attr-defined]
        self._OrderedList__index_items.append(Chunk(text=f"{ABCOrderedList.__int_to_abc(n)}."))  # type: ignore[attr-defined]

        # return
        return self

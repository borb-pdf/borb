#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""List of layout elements with Roman numeral labels."""

from __future__ import annotations

from borb.pdf.layout_element.list.ordered_list import OrderedList
from borb.pdf.layout_element.text.chunk import Chunk

import typing

if typing.TYPE_CHECKING:
    from borb.pdf.layout_element.layout_element import LayoutElement


class RomanNumeralOrderedList(OrderedList):
    """List of layout elements with Roman numeral labels."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __int_to_roman(value: int) -> str:
        """Convert an integer to its Roman numeral representation.

        This function takes an integer and converts it into a Roman numeral string.
        It handles values typically from 1 to 3999, which are the common range for Roman numerals.

        :param value: The integer to be converted
        :return: The roman numeral representation
        """
        assert value > 0, "Roman numerals must be between 1 and 3999."
        assert value < 4000, "Roman numerals must be between 1 and 3999."
        ints = (1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1)
        nums = ("M", "CM", "D", "CD", "C", "XC", "L", "XL", "X", "IX", "V", "IV", "I")
        result = []
        for i in range(len(ints)):
            count = int(value / ints[i])
            result.append(nums[i] * count)
            value -= ints[i] * count
        return "".join(result)

    #
    # PUBLIC
    #

    def append_layout_element(
        self, layout_element: LayoutElement
    ) -> RomanNumeralOrderedList:
        """Append an item with a Roman numeral index.

        :param layout_element: Element to append.
        :return: This list, for chaining.
        """
        self._List__list_items.append(layout_element)  # type: ignore[attr-defined]

        # add Chunk as index item
        n: int = len(self._List__list_items)  # type: ignore[attr-defined]
        self._OrderedList__index_items.append(Chunk(text=f"{RomanNumeralOrderedList.__int_to_roman(n)}."))  # type: ignore[attr-defined]

        # return
        return self

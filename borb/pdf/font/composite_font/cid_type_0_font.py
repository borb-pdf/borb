#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Provide width lookup for PDF CIDFont Type 0."""

import typing

from borb.pdf.font.font import Font


class CIDType0Font(Font):
    """Represent a CIDFont Type 0 and its width metrics."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_width(
        self,
        text: typing.List[typing.Tuple[int, str]],  # type: ignore[override]
        character_spacing: float = 0,
        font_size: float = 12,
        word_spacing: float = 0,
    ) -> int:
        """Measure text using the CID font's width table.

        If the W table is absent, return DW directly (1000 by default).
        Otherwise, compute the advance in points and round up.

        :param text: Pairs of a CID and its associated glyph name.
        :param character_spacing: Spacing between characters.
        :param font_size: Font size in points.
        :param word_spacing: Additional spacing for spaces.
        """
        # Default value: none (the DW value shall be used for all glyphs).
        if "W" not in self:
            return self.get("DW", 1000)

        assert "W" in self
        W: typing.List[typing.Union[int, typing.List[int]]] = self.get("W", [])

        # loop over cids to determine widths
        cid_width_cache: typing.Dict[int, float] = {}
        cid_widths: typing.List[float] = []
        for cid, character_name in text:

            # IF the item is cached
            # THEN use the cache
            if cid in cid_width_cache:
                cid_widths += [cid_width_cache[cid]]
                continue

            # <cid> [<width> ... <width>]
            index: typing.Optional[int] = next(
                iter(
                    [
                        i
                        for i in range(0, len(W))
                        if isinstance(W[i], int)
                        and (i + 1) < len(W)
                        and isinstance(W[i + 1], list)
                        and W[i] <= cid < W[i] + len(W[i + 1])  # type: ignore[arg-type, operator]
                    ]
                ),
                None,
            )
            if index is not None:
                cid_widths += [W[index + 1][cid - W[index]]]  # type: ignore[index, operator]
                cid_width_cache[cid] = cid_widths[-1]
                continue

            # <cid> <cid> <width>
            index = next(
                iter(
                    [
                        i
                        for i in range(0, len(W))
                        if isinstance(W[i], int)
                        and (i + 1) < len(W)
                        and (isinstance(W[i + 1], float) or isinstance(W[i + 1], int))
                        and (i + 2) < len(W)
                        and (isinstance(W[i + 2], float) or isinstance(W[i + 2], int))
                        and W[i] <= cid <= W[i + 1]  # type: ignore[operator]
                    ]
                )
            )
            if index is not None:
                cid_widths += [W[index + 2]]  # type: ignore[list-item]
                cid_width_cache[cid] = cid_widths[-1]
                continue

            # DW
            cid_widths += [self.get("DW", 1000)]
            cid_width_cache[cid] = cid_widths[-1]

        # normalize
        cid_widths = [w / 1000 for w in cid_widths]

        # apply character spacing
        cid_widths = [(w + character_spacing) for w in cid_widths]
        cid_widths[-1] -= character_spacing

        # apply word spacing
        cid_widths = [
            (cid_widths[i] + word_spacing) if text[i][1] == "space" else cid_widths[i]
            for i in range(0, len(text))
        ]

        # apply font size
        import math

        return math.ceil(sum(cid_widths) * font_size)

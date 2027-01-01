#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Extract ruled tables from positioned line and text events."""

from __future__ import annotations

import collections
import math
import typing

from borb.pdf.toolkit.sink.sink import Sink
from borb.pdf.toolkit.source.event.end_page_event import EndPageEvent
from borb.pdf.toolkit.source.event.shape_fill_event import ShapeFillEvent
from borb.pdf.toolkit.source.event.shape_stroke_event import ShapeStrokeEvent
from borb.pdf.toolkit.source.event.text_event import TextEvent

if typing.TYPE_CHECKING:
    from borb.pdf.toolkit.event import Event

# A horizontal line is (y, x_start, x_end), a vertical line (x, y_start, y_end).
_Line = typing.Tuple[float, float, float]
_Box = typing.Tuple[float, float, float, float]
_Text = typing.Tuple[float, float, float, float, float, str]

ExtractedTableCell = typing.TypedDict(
    "ExtractedTableCell",
    {
        "bounding_box": _Box,
        "column": int,
        "column_span": int,
        "row": int,
        "row_span": int,
        "text": str,
    },
)
ExtractedTable = typing.TypedDict(
    "ExtractedTable",
    {
        "bounding_box": _Box,
        "cells": typing.List[ExtractedTableCell],
        "number_of_columns": int,
        "number_of_rows": int,
    },
)


class GetTables(Sink):
    """Detect closed, axis-aligned ruled tables, including merged cells.

    This is geometric extraction, not OCR or inference of borderless tables.
    Ambiguous or incomplete grids are ignored rather than inventing cells.
    """

    #
    # CONSTRUCTOR
    #

    def __init__(self, tolerance: float = 1.0):
        """Set the maximum coordinate difference and border gap in points."""
        super().__init__()
        assert math.isfinite(tolerance) and tolerance > 0
        self.__tolerance: float = tolerance
        self.__horizontal: typing.List[_Line] = []
        self.__vertical: typing.List[_Line] = []
        self.__text: typing.List[TextEvent] = []
        self.__tables: typing.Dict[int, typing.List[ExtractedTable]] = {}

    #
    # PRIVATE
    #

    def __add_line(self, x0: float, y0: float, x1: float, y1: float) -> None:
        t = self.__tolerance
        if not all(math.isfinite(v) for v in (x0, y0, x1, y1)):
            return
        if abs(y1 - y0) <= t and abs(x1 - x0) > 2 * t:
            self.__horizontal.append(((y0 + y1) / 2, min(x0, x1), max(x0, x1)))
        elif abs(x1 - x0) <= t and abs(y1 - y0) > 2 * t:
            self.__vertical.append(((x0 + x1) / 2, min(y0, y1), max(y0, y1)))

    def __assign_text(
        self,
        cells: typing.List[ExtractedTableCell],
        owners: typing.List[typing.List[int]],
        xs: typing.List[float],
        ys: typing.List[float],
    ) -> None:
        # Resolve points against the elementary grid, then look up merged cells.
        def owner(x: float, y: float) -> typing.Optional[int]:
            column = GetTables.__interval(xs, x)
            row = GetTables.__interval(ys, y)
            if column is None or row is None:
                return None
            return owners[len(ys) - 2 - row][column]

        fragments: typing.Dict[int, typing.List[_Text]] = collections.defaultdict(list)
        for event in self.__text:
            text = event.get_text()
            if not text:
                continue
            x, y = event.get_x(), event.get_y()
            width, height = event.get_width(), event.get_height()
            cy = y + height / 2
            if x + width < xs[0] or x >= xs[-1] or not ys[0] <= cy < ys[-1]:
                continue
            left = owner(x, cy)
            right = owner(x + max(0, width - 0.000001), cy)
            positions = event.get_glyph_positions()
            # Most events belong to one cell. A single PDF text operation can
            # also span several cells (e.g. large character spacing).
            if (left is not None and left == right) or len(positions) != len(text):
                index = owner(x + width / 2, cy)
                if index is not None:
                    fragments[index].append(
                        (x, y, width, height, event.get_font_size(), text)
                    )
                continue
            # Group consecutive glyphs that belong to the same cell.
            start = 0
            while start < len(text):
                gx, gy = positions[start]
                index = owner(gx + 0.000001, gy + height / 2)
                end = start + 1
                while (
                    end < len(text)
                    and owner(
                        positions[end][0] + 0.000001, positions[end][1] + height / 2
                    )
                    == index
                ):
                    end += 1
                if index is not None:
                    end_x = (
                        min(x + width, positions[end][0])
                        if end < len(text)
                        else x + width
                    )
                    fragments[index].append(
                        (
                            gx,
                            gy,
                            max(0, end_x - gx),
                            height,
                            event.get_font_size(),
                            text[start:end],
                        )
                    )
                start = end
        for index, cell in enumerate(cells):
            cell["text"] = GetTables.__join_text(fragments.get(index, []))

    def __border(
        self,
        intervals: typing.List[typing.Tuple[float, float]],
        start: float,
        end: float,
    ) -> int:
        # 1: complete border, 0: absent, -1: partially covered/ambiguous.
        t = self.__tolerance
        for lo, hi in intervals:
            if lo <= start + t and hi >= end - t:
                return 1
        if any(min(hi, end) - max(lo, start) > t for lo, hi in intervals):
            return -1
        return 0

    def __clusters(
        self, horizontal: typing.List[_Line], vertical: typing.List[_Line]
    ) -> typing.List[typing.Tuple[typing.List[_Line], typing.List[_Line]]]:
        t = self.__tolerance
        # Intersections connect perpendicular lines. Collinear fragments have
        # already been joined, including repeated borders of adjacent cells.
        neighbors: typing.List[typing.Set[int]] = [set() for _ in horizontal + vertical]
        offset = len(horizontal)
        for i, (y, left, right) in enumerate(horizontal):
            for j, (x, bottom, top) in enumerate(vertical):
                if left - t <= x <= right + t and bottom - t <= y <= top + t:
                    neighbors[i].add(offset + j)
                    neighbors[offset + j].add(i)

        # Ignore dangling strokes that cannot form a closed cell.
        pending = collections.deque(
            i for i, edges in enumerate(neighbors) if len(edges) < 2
        )
        while pending:
            i = pending.popleft()
            for j in neighbors[i]:
                neighbors[j].discard(i)
                if len(neighbors[j]) == 1:
                    pending.append(j)
            neighbors[i].clear()

        result: typing.List[typing.Tuple[typing.List[_Line], typing.List[_Line]]] = []
        seen: typing.Set[int] = set()
        for i, edges in enumerate(neighbors):
            if not edges or i in seen:
                continue
            hs: typing.List[_Line] = []
            vs: typing.List[_Line] = []
            queue = [i]
            seen.add(i)
            while queue:
                j = queue.pop()
                if j < offset:
                    hs.append(horizontal[j])
                else:
                    vs.append(vertical[j - offset])
                for k in neighbors[j] - seen:
                    seen.add(k)
                    queue.append(k)
            result.append((hs, vs))
        return result

    def __extract_table(
        self, horizontal: typing.List[_Line], vertical: typing.List[_Line]
    ) -> typing.Optional[ExtractedTable]:
        # The grid is determined by all unique perpendicular line coordinates.
        xs = sorted({line[0] for line in vertical})
        ys = sorted({line[0] for line in horizontal})
        rows, columns = len(ys) - 1, len(xs) - 1
        if rows < 1 or columns < 1 or rows * columns < 2:
            return None
        h: typing.Dict[float, typing.List[typing.Tuple[float, float]]] = (
            collections.defaultdict(list)
        )
        v: typing.Dict[float, typing.List[typing.Tuple[float, float]]] = (
            collections.defaultdict(list)
        )
        for coordinate, start, end in horizontal:
            h[coordinate].append((start, end))
        for coordinate, start, end in vertical:
            v[coordinate].append((start, end))

        # A table must have a complete rectangular outer border.
        if any(self.__border(h[y], xs[0], xs[-1]) != 1 for y in (ys[0], ys[-1])):
            return None
        if any(self.__border(v[x], ys[0], ys[-1]) != 1 for x in (xs[0], xs[-1])):
            return None

        # Classify every elementary cell boundary, ordered top to bottom.
        hb = [
            [self.__border(h[y], xs[c], xs[c + 1]) for c in range(columns)]
            for y in reversed(ys)
        ]
        vb = [
            [self.__border(v[x], ys[rows - r - 1], ys[rows - r]) for x in xs]
            for r in range(rows)
        ]
        if any(-1 in borders for borders in hb + vb):
            return None

        # Flood fill through missing separators to discover merged cells.
        owners = [[-1] * columns for _ in range(rows)]
        cells: typing.List[ExtractedTableCell] = []
        for r in range(rows):
            for c in range(columns):
                if owners[r][c] != -1:
                    continue
                index = len(cells)
                region = [(r, c)]
                owners[r][c] = index
                for rr, cc in region:
                    adjacent = (
                        (rr - 1, cc, hb[rr][cc]),
                        (rr + 1, cc, hb[rr + 1][cc]),
                        (rr, cc - 1, vb[rr][cc]),
                        (rr, cc + 1, vb[rr][cc + 1]),
                    )
                    for nr, nc, border in adjacent:
                        if (
                            border == 0
                            and 0 <= nr < rows
                            and 0 <= nc < columns
                            and owners[nr][nc] == -1
                        ):
                            owners[nr][nc] = index
                            region.append((nr, nc))
                r0, r1 = min(p[0] for p in region), max(p[0] for p in region)
                c0, c1 = min(p[1] for p in region), max(p[1] for p in region)
                # Reject L-shaped merges or a surviving border inside a merge.
                if len(region) != (r1 - r0 + 1) * (c1 - c0 + 1):
                    return None
                if any(
                    hb[rr][cc]
                    for rr in range(r0 + 1, r1 + 1)
                    for cc in range(c0, c1 + 1)
                ):
                    return None
                if any(
                    vb[rr][cc]
                    for rr in range(r0, r1 + 1)
                    for cc in range(c0 + 1, c1 + 1)
                ):
                    return None
                cells.append(
                    {
                        "bounding_box": (
                            xs[c0],
                            ys[rows - r1 - 1],
                            xs[c1 + 1] - xs[c0],
                            ys[rows - r0] - ys[rows - r1 - 1],
                        ),
                        "column": c0,
                        "column_span": c1 - c0 + 1,
                        "row": r0,
                        "row_span": r1 - r0 + 1,
                        "text": "",
                    }
                )
        self.__assign_text(cells, owners, xs, ys)
        return {
            "bounding_box": (xs[0], ys[0], xs[-1] - xs[0], ys[-1] - ys[0]),
            "cells": cells,
            "number_of_columns": columns,
            "number_of_rows": rows,
        }

    @staticmethod
    def __interval(
        coordinates: typing.List[float], value: float
    ) -> typing.Optional[int]:
        # Half-open elementary intervals; binary search avoids scanning cells.
        if not coordinates[0] <= value < coordinates[-1]:
            return None
        lo, hi = 0, len(coordinates) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if coordinates[mid] <= value:
                lo = mid
            else:
                hi = mid
        return lo

    @staticmethod
    def __join_text(fragments: typing.List[_Text]) -> str:
        # Group runs into lines by baseline, then order each line left to right.
        lines: typing.List[typing.List[_Text]] = []
        for fragment in sorted(fragments, key=lambda p: (-p[1], p[0])):
            if not lines or abs(lines[-1][0][1] - fragment[1]) > max(
                1, fragment[3] / 2
            ):
                lines.append([])
            lines[-1].append(fragment)
        result: typing.List[str] = []
        for line in lines:
            text = ""
            end: typing.Optional[float] = None
            for x, _, width, _, font_size, value in sorted(line, key=lambda p: p[0]):
                if (
                    end is not None
                    and x - end > 0.25 * font_size
                    and not text.endswith(" ")
                    and not value.startswith(" ")
                ):
                    text += " "
                text += value
                end = x + width
            result.append(text.strip())
        return "\n".join(result)

    def __normalize(self, lines: typing.List[_Line]) -> typing.List[_Line]:
        # Snap close line coordinates and join overlapping or touching intervals.
        groups: typing.List[typing.List[_Line]] = []
        for line in sorted(lines):
            if not groups or line[0] - groups[-1][0][0] > self.__tolerance:
                groups.append([])
            groups[-1].append(line)
        result: typing.List[_Line] = []
        for group in groups:
            coordinate = (group[0][0] + group[-1][0]) / 2
            intervals: typing.List[typing.Tuple[float, float]] = []
            for _, start, end in sorted(group, key=lambda line: (line[1], line[2])):
                if intervals and start <= intervals[-1][1] + self.__tolerance:
                    intervals[-1] = (intervals[-1][0], max(end, intervals[-1][1]))
                else:
                    intervals.append((start, end))
            result.extend((coordinate, start, end) for start, end in intervals)
        return result

    #
    # PUBLIC
    #

    def get_output(self) -> typing.Dict[int, typing.List[ExtractedTable]]:
        """Return tables keyed by zero-based page index, in reading order.

        Each table contains its bounding box (x, y, width, height), row and
        column counts and cells in row-major order. Cell indices are zero-based
        from the top left. A merged cell occurs once, with its row/column span.
        Bounding boxes are in PDF user-space points, with the origin at bottom left.
        """
        return self.__tables

    def process(self, event: Event) -> None:
        """Collect line and text events, then reconstruct tables at page end."""
        if isinstance(event, ShapeStrokeEvent):
            for (x0, y0), (x1, y1) in event.get_shape():
                self.__add_line(x0, y0, x1, y1)
        elif isinstance(event, ShapeFillEvent):
            # Some PDFs draw rules as thin filled rectangles instead of strokes.
            edges = [(p, q) for p, q in event.get_shape() if p != q]
            if len(edges) != 4 or not all(
                p[0] == q[0] or p[1] == q[1] for p, q in edges
            ):
                return
            x, y = event.get_x(), event.get_y()
            width, height = event.get_width(), event.get_height()
            t = self.__tolerance
            if 0 < height <= t and width > 2 * t:
                self.__add_line(x, y + height / 2, x + width, y + height / 2)
            elif 0 < width <= t and height > 2 * t:
                self.__add_line(x + width / 2, y, x + width / 2, y + height)
        elif isinstance(event, TextEvent):
            self.__text.append(event)
        elif isinstance(event, EndPageEvent):
            tables: typing.List[ExtractedTable] = []
            for hs, vs in self.__clusters(
                self.__normalize(self.__horizontal), self.__normalize(self.__vertical)
            ):
                table = self.__extract_table(hs, vs)
                if table is not None:
                    tables.append(table)
            page_nr = (
                event.get_page_nr()
                if event.get_page().get_document() is not None
                else 0
            )
            self.__tables[page_nr] = sorted(
                tables,
                key=lambda table: (
                    -table["bounding_box"][1] - table["bounding_box"][3],
                    table["bounding_box"][0],
                ),
            )
            self.__horizontal.clear()
            self.__vertical.clear()
            self.__text.clear()

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Lay out a table of contents on a PDF page."""

from __future__ import annotations

import typing

from borb.pdf.color.hex_color import HexColor
from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts
from borb.pdf.layout_element.layout_element import LayoutElement
from borb.pdf.layout_element.table.fixed_column_width_table import FixedColumnWidthTable
from borb.pdf.layout_element.table.table import Table
from borb.pdf.layout_element.text.paragraph import Paragraph
from borb.pdf.page import Page
from borb.pdf.primitives import name, reference

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.document import Document
    from borb.pdf.font.font import Font


_Entry = typing.Tuple[int, Page, str]
_Row = typing.Tuple[Table, int, typing.Optional[Page]]
_PagePath = typing.Tuple[Page, typing.List[dict]]


class TableOfContents(Page):
    """Render collected headings, page numbers and links on one or more pages."""

    #
    # CONSTRUCTOR
    #
    def __init__(
        self,
        height_in_points: int = 842,
        table_of_contents_font_color: typing.Optional[Color] = None,
        table_of_contents_font: typing.Optional[Font] = None,
        table_of_contents_font_size: int = 17,
        table_of_contents_title: str = "Contents",
        width_in_points: int = 595,
    ):
        """Initialize a table-of-contents page and its text style.

        :param height_in_points: The page height in points.
        :param table_of_contents_font_color: The title color, or None for the default.
        :param table_of_contents_font: The font, or None for Helvetica.
        :param table_of_contents_font_size: The title font size in points.
        :param table_of_contents_title: The title shown above the entries.
        :param width_in_points: The page width in points.
        """
        # fmt: off
        super().__init__(height_in_points, width_in_points)
        self.__pages: typing.List[Page] = [self]
        self.__rendered_signature: typing.Optional[tuple] = None
        self.__table_of_contents_font_color: Color = table_of_contents_font_color or HexColor("2F5496")
        font = table_of_contents_font or Standard14Fonts.get("Helvetica")
        assert font is not None
        self.__table_of_contents_font: Font = font
        self.__table_of_contents_font_size: int = table_of_contents_font_size
        self.__table_of_contents_title: str = table_of_contents_title
        # fmt: on

        # A document without headings still has a visible contents title.
        width, height = self.get_size()
        margin_x, margin_y = int(width * 0.1), int(height * 0.1)
        available_space = (width - 2 * margin_x, height - 2 * margin_y)
        title = self.__create_title_row()
        title_height = title.get_size(available_space)[1]
        if title_height > available_space[1]:
            raise ValueError("The table of contents title does not fit on the page.")
        title.paint(
            (
                margin_x,
                height - margin_y - title_height,
                available_space[0],
                title_height,
            ),
            self,
        )

    #
    # PRIVATE
    #

    def __create_entry_row(
        self, number: str, level: int, page_number: int, text: str
    ) -> Table:
        table = FixedColumnWidthTable(
            number_of_rows=1, number_of_columns=3, column_widths=[10, 80, 10]
        )
        table.append_layout_element(
            Paragraph(number, font=self.__table_of_contents_font)
        )
        table.append_layout_element(
            Paragraph(
                text,
                font=self.__table_of_contents_font,
                padding_left=9 * level,
            )
        )
        table.append_layout_element(
            Paragraph(
                str(page_number),
                font=self.__table_of_contents_font,
                text_alignment=LayoutElement.TextAlignment.RIGHT,
                horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            )
        )
        table.no_borders()
        table.set_padding_on_all_cells(3, 3, 3, 3)
        return table

    def __create_title_row(self) -> Table:
        table = FixedColumnWidthTable(
            number_of_rows=1, number_of_columns=3, column_widths=[10, 80, 10]
        )
        table.append_layout_element(
            Table.TableCell(
                Paragraph(
                    text=self.__table_of_contents_title,
                    padding_bottom=20,
                    font=self.__table_of_contents_font,
                    font_size=self.__table_of_contents_font_size,
                    font_color=self.__table_of_contents_font_color,
                ),
                column_span=3,
                row_span=1,
            )
        )
        table.no_borders()
        table.set_padding_on_all_cells(3, 3, 3, 3)
        return table

    @staticmethod
    def __get_entries(
        document: Document, pages: typing.List[Page]
    ) -> typing.List[_Entry]:
        # The outline is the source of truth, including headings painted
        # before the table of contents was inserted.
        root = document.get("Trailer", {}).get("Root", {}).get("Outlines", {})
        if isinstance(root, reference):
            root = root.get_referenced_object()
        if not isinstance(root, dict):
            return []
        todo = [(0, root.get("First"))]
        seen: typing.Set[int] = set()
        entries: typing.List[_Entry] = []
        while todo:
            level, outline = todo.pop()
            if isinstance(outline, reference):
                outline = outline.get_referenced_object()
            if not isinstance(outline, dict) or id(outline) in seen:
                continue
            seen.add(id(outline))
            todo.append((level, outline.get("Next")))
            todo.append((level + 1, outline.get("First")))
            destination = outline.get("Dest")
            if isinstance(destination, reference):
                destination = destination.get_referenced_object()
            if not isinstance(destination, list) or not destination:
                continue
            target = destination[0]
            if isinstance(target, reference):
                target = target.get_referenced_object()
            # Older borb documents used zero-based integer destinations.
            if isinstance(target, int) and 0 <= target < len(pages):
                target = pages[target]
            title = outline.get("Title")
            if isinstance(target, Page) and isinstance(title, str):
                entries.append((level, target, title))
        return entries

    @staticmethod
    def __get_page_paths(document: Document) -> typing.List[_PagePath]:
        """Collect pages and their page-tree ancestors in document order."""
        todo: typing.List[typing.Tuple[typing.Any, typing.List[dict]]] = [
            (document["Trailer"]["Root"]["Pages"], [])
        ]
        pages: typing.List[_PagePath] = []
        while todo:
            node, ancestors = todo.pop()
            if isinstance(node, Page):
                pages.append((node, ancestors))
            elif isinstance(node, dict):
                todo.extend(
                    (child, ancestors + [node])
                    for child in reversed(node.get("Kids", []))
                )
        return pages

    def __paginate(
        self,
        available_space: typing.Tuple[int, int],
        entries: typing.List[_Entry],
        page_numbers: typing.Dict[int, int],
        number_of_pages_before_toc: int,
        number_of_toc_pages: int,
    ) -> typing.List[typing.List[_Row]]:
        title = self.__create_title_row()
        title_height = title.get_size(available_space)[1]
        height = available_space[1]
        if title_height > height:
            raise ValueError("The table of contents title does not fit on the page.")

        pages: typing.List[typing.List[_Row]] = [[(title, title_height, None)]]
        used_height = title_height
        numbers: typing.List[typing.Tuple[int, int]] = []
        for outline_level, target, text in entries:
            page_number = page_numbers.get(id(target))
            if page_number is None:
                continue
            if page_number > number_of_pages_before_toc:
                page_number += number_of_toc_pages

            # A skipped level uses the nearest preceding parent. Going back
            # several levels resets every intervening counter.
            number = 1
            while numbers and numbers[-1][0] >= outline_level:
                number = numbers.pop()[1] + 1
            numbers.append((outline_level, number))
            table = self.__create_entry_row(
                number=".".join(str(n) for _, n in numbers),
                level=len(numbers) - 1,
                page_number=page_number,
                text=text,
            )
            row_height = table.get_size(available_space)[1]
            if row_height > height:
                raise ValueError("A table of contents entry does not fit on the page.")
            if used_height + row_height > height:
                pages.append([])
                used_height = 0
            pages[-1].append((table, row_height, target))
            used_height += row_height

        return pages

    def __replace_continuations(
        self,
        document: Document,
        page_paths: typing.List[_PagePath],
        continuations: typing.List[Page],
    ) -> None:
        # Page dictionaries can be equal in value, so locate and replace
        # generated pages by identity and maintain the page-tree counts.
        old_ids = {id(page) for page in self.__pages[1:]}
        for page, ancestors in page_paths:
            if id(page) not in old_ids:
                continue
            parent = ancestors[-1]
            parent["Kids"] = [child for child in parent["Kids"] if child is not page]
            for ancestor in ancestors:
                ancestor["Count"] -= 1

        ancestors = next(path for page, path in page_paths if page is self)
        parent = ancestors[-1]
        index = next(i for i, page in enumerate(parent["Kids"]) if page is self)
        parent["Kids"][index + 1 : index + 1] = continuations
        for ancestor in ancestors:
            ancestor["Count"] += len(continuations)
        for page in [self] + continuations:
            page[name("Parent")] = parent
            page._Page__document = document  # type: ignore[attr-defined]
        self.__pages = [self] + continuations

    #
    # PUBLIC
    #

    def refresh(self, document: typing.Optional[Document] = None) -> None:
        """Rebuild the contents from the document's current outline and page order.

        Headings refresh the contents automatically. Call this after inserting
        the contents late, or after subsequently inserting or removing pages.

        :param document: The document containing this page, or None to use its linked document.
        """
        document = document if document is not None else self.get_document()
        if document is None:
            raise ValueError(
                "Append the table of contents to a document before refreshing it."
            )

        page_paths = TableOfContents.__get_page_paths(document)
        pages = [page for page, _ in page_paths]
        if not any(page is self for page in pages):
            raise ValueError("The table of contents is not in this document.")
        start_index = next(i for i, page in enumerate(pages) if page is self)
        old_page_ids = {id(page) for page in self.__pages}
        number_of_pages_before_toc = sum(
            id(page) not in old_page_ids for page in pages[:start_index]
        )
        page_numbers = {
            id(page): i
            for i, page in enumerate(
                (page for page in pages if id(page) not in old_page_ids), start=1
            )
        }

        entries = TableOfContents.__get_entries(document, pages)
        signature = (
            id(document),
            start_index,
            tuple(page_numbers),
            tuple((level, id(target), text) for level, target, text in entries),
            self.get_size(),
        )
        if signature == self.__rendered_signature and all(
            i < len(pages) and pages[i] is page
            for i, page in enumerate(self.__pages, start=start_index)
        ):
            return

        # Measure using the same margins as SingleColumnLayout, not the full
        # media box. Resolve page numbers against the final TOC page count.
        width, height = self.get_size()
        margin_x, margin_y = int(width * 0.1), int(height * 0.1)
        available_space = (width - 2 * margin_x, height - 2 * margin_y)
        number_of_toc_pages = 1
        tried_counts: typing.Set[int] = set()
        while number_of_toc_pages not in tried_counts:
            tried_counts.add(number_of_toc_pages)
            rows = self.__paginate(
                available_space,
                entries,
                page_numbers,
                number_of_pages_before_toc,
                number_of_toc_pages,
            )
            if len(rows) == number_of_toc_pages:
                break
            number_of_toc_pages = len(rows)
        else:
            raise ValueError("The table of contents page count did not stabilize.")

        # Render the measured rows without touching Table's private internals.
        rendered_pages: typing.List[Page] = []
        for page_rows in rows:
            rendered = Page(height_in_points=height, width_in_points=width)
            y = height - margin_y
            for table, row_height, target in page_rows:
                y -= row_height
                table.paint((margin_x, y, available_space[0], row_height), rendered)
                if target is not None:
                    rendered.setdefault("Annots", []).append(
                        {
                            name("Type"): name("Annot"),
                            name("Subtype"): name("Link"),
                            name("Rect"): [
                                margin_x,
                                y,
                                margin_x + available_space[0],
                                y + row_height,
                            ],
                            name("Border"): [0, 0, 0],
                            name("Dest"): [target, name("Fit")],
                        }
                    )
            rendered_pages.append(rendered)

        # Keep the original placeholder's identity and replace only its
        # generated continuation pages.
        self.__replace_continuations(document, page_paths, rendered_pages[1:])
        for key in ("Contents", "Resources", "ProcSet", "Annots"):
            self.pop(key, None)
            if key in rendered_pages[0]:
                self[key] = rendered_pages[0][key]

        self.__rendered_signature = signature
        # Rendering creates new objects. A previous write may have cached an
        # outdated cross-reference table.
        document["XRef"] = []

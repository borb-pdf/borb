#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Manage PDF documents, page trees, and metadata."""

from __future__ import annotations

import datetime
import typing

from borb.pdf.page import Page
from borb.pdf.primitives import name, hexstr, datestr

if typing.TYPE_CHECKING:
    from borb.pdf.conformance import Conformance
    from borb.pdf.primitives import PDFType


class Document(dict):
    """Store the page tree, metadata, and other objects of a PDF document."""

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        conformance: typing.Optional[Conformance] = None,
        on_non_conformance_print_warning: bool = True,
        on_non_conformance_throw_assert: bool = False,
    ):
        """Initialize an empty document with optional conformance settings.

        :param conformance: The target PDF conformance level, or None.
        :param on_non_conformance_print_warning: Whether to record the warning preference.
        :param on_non_conformance_throw_assert: Whether to record the assertion preference.
        """
        super().__init__()
        self._was_read_encrypted: bool = False
        self.__conformance_at_create: typing.Optional[Conformance] = conformance
        self.__on_non_conformance_print_warning: bool = on_non_conformance_print_warning
        self.__on_non_conformance_throw_assert: bool = on_non_conformance_throw_assert

    #
    # PRIVATE
    #

    @staticmethod
    def __get_now_as_date_str() -> str:
        return datestr(datetime.datetime.now().strftime("D:%Y%m%d%H%M%SZ00"))

    @staticmethod
    def __get_random_id() -> hexstr:
        import random

        return hexstr(
            "".join([random.choice("0123456789ABCDEF") for _ in range(0, 32)])
        )

    def __setup_document_skeleton(self) -> None:
        # /XRef
        if "XRef" not in self:
            self[name("XRef")] = {}

        # /Trailer
        if "Trailer" not in self:
            self[name("Trailer")] = {}

        # /Trailer /ID
        if "ID" not in self["Trailer"]:
            self["Trailer"][name("ID")] = [Document.__get_random_id()]
            self["Trailer"][name("ID")] += [self["Trailer"]["ID"][0]]

        # /Trailer /Info
        if "Info" not in self["Trailer"]:
            self["Trailer"][name("Info")] = {}

        # /Trailer /Info /CreationDate
        if "CreationDate" not in self["Trailer"]["Info"]:
            self["Trailer"]["Info"][
                name("CreationDate")
            ] = Document.__get_now_as_date_str()

        # /Trailer /Info /ModDate
        if "ModDate" not in self["Trailer"]["Info"]:
            self["Trailer"]["Info"][name("ModDate")] = Document.__get_now_as_date_str()

        # /Trailer /Info /Producer
        if "Producer" not in self["Trailer"]["Info"]:
            self["Trailer"]["Info"][name("Producer")] = "borb"

        # /Trailer /Root
        if "Root" not in self["Trailer"]:
            self["Trailer"][name("Root")] = {}

        # /Trailer /Root /Type
        if "Type" not in self["Trailer"]["Root"]:
            self["Trailer"]["Root"][name("Type")] = name("Catalog")

        # /Trailer /Root /Pages
        if "Pages" not in self["Trailer"]["Root"]:
            self["Trailer"]["Root"][name("Pages")] = {}

        # /Trailer /Root /Pages /Type
        if "Type" not in self["Trailer"]["Root"]["Pages"]:
            self["Trailer"]["Root"]["Pages"][name("Type")] = name("Pages")

        # /Trailer /Root /Pages /Count
        if "Count" not in self["Trailer"]["Root"]["Pages"]:
            self["Trailer"]["Root"]["Pages"][name("Count")] = 0

        # /Trailer /Root /Pages /Kids
        if "Kids" not in self["Trailer"]["Root"]["Pages"]:
            self["Trailer"]["Root"]["Pages"][name("Kids")] = []

    #
    # PUBLIC
    #

    def append_document(self, other: Document) -> Document:
        """Append the other document's pages without copying them.

        :param other: The document that supplies the pages.
        :return: This document.
        """
        # setup (document) skeleton
        self.__setup_document_skeleton()

        # append all pages
        for i in range(0, other.get_number_of_pages()):
            self.append_page(page=other.get_page(i))

        # return
        return self

    def append_page(self, page: Page) -> Document:
        """Append a page and link it to this document.

        :param page: The page to append.
        :return: This document.
        """
        # setup (document) skeleton
        self.__setup_document_skeleton()

        # add page
        self["Trailer"]["Root"]["Pages"]["Kids"] += [page]
        self["Trailer"]["Root"]["Pages"]["Count"] += 1

        # link Page to parent
        page[name("Parent")] = self["Trailer"]["Root"]["Pages"]

        # link Page to Document
        page._Page__document = self  # type: ignore[attr-defined]

        # return
        return self

    def get_author(self) -> typing.Optional[str]:
        """Return the author from the document information dictionary, or None."""
        return self.get("Trailer", {}).get("Info", {}).get("Author", None)

    def get_conformance_at_create(self) -> typing.Optional[Conformance]:
        """Return the conformance target supplied at construction, or None."""
        return self.__conformance_at_create

    def get_creation_date(self) -> typing.Optional[datetime.datetime]:
        """Return the creation date from the document information dictionary.

        Only the format D:%Y%m%d%H%M%S+00'00' is accepted. The result is a naive
        datetime, or None if the entry is missing or cannot be parsed.
        """
        creation_date_str: typing.Optional[str] = (
            self.get("Trailer", {}).get("Info", {}).get("CreationDate", None)
        )
        if creation_date_str is None:
            return None
        try:
            return datetime.datetime.strptime(
                creation_date_str, "D:%Y%m%d%H%M%S+00'00'"
            )
        except:
            return None

    def get_keywords(self) -> typing.Optional[str]:
        """Return the keywords string from the document information dictionary, or None."""
        return self.get("Trailer", {}).get("Info", {}).get("Keywords", None)

    def get_modification_date(self) -> typing.Optional[datetime.datetime]:
        """Return the modification date from the document information dictionary.

        Only the format D:%Y%m%d%H%M%S+00'00' is accepted. The result is a naive
        datetime, or None if the entry is missing or cannot be parsed.
        """
        modification_date_str: typing.Optional[str] = (
            self.get("Trailer", {}).get("Info", {}).get("ModDate", None)
        )
        if modification_date_str is None:
            return None
        try:
            return datetime.datetime.strptime(
                modification_date_str, "D:%Y%m%d%H%M%S+00'00'"
            )
        except:
            return None

    def get_number_of_pages(self) -> int:
        """Return the page tree count, or zero if it is missing."""
        return self.get("Trailer", {}).get("Root", {}).get("Pages", {}).get("Count", 0)

    def get_page(self, index: int) -> Page:
        """Return the page at the given index in page-tree order.

        :param index: A zero-based index; negative values count from the end.
        :raises IndexError: If the index is outside the page list.
        """
        pages_in_order = [self["Trailer"]["Root"]["Pages"]]
        i: int = 0
        while i < len(pages_in_order):
            n = pages_in_order[i]

            # page tree nodes are exploded and processed in next turn
            if isinstance(n, dict) and "Kids" in n:
                pages_in_order = (
                    pages_in_order[0:i]
                    + [x for x in n["Kids"]]
                    + pages_in_order[i + 1 :]
                )
                continue

            # IF we processed a Page
            # THEN move ahead by 1
            assert isinstance(n, Page), "Expected a Page in the document's page tree."
            if isinstance(n, Page):
                i += 1

        # return
        return pages_in_order[index]

    def get_producer(self) -> typing.Optional[str]:
        """Return the producer from the document information dictionary, or None."""
        return self.get("Trailer", {}).get("Info", {}).get("Producer", None)

    def get_subject(self) -> typing.Optional[str]:
        """Return the subject from the document information dictionary, or None."""
        return self.get("Trailer", {}).get("Info", {}).get("Subject", None)

    def get_title(self) -> typing.Optional[str]:
        """Return the title from the document information dictionary, or None."""
        return self.get("Trailer", {}).get("Info", {}).get("Title", None)

    def insert_page(self, page: Page, index: int = -1) -> Document:
        """Insert a page at the given position in the page tree.

        :param page: The page to insert.
        :param index: The zero-based position, or -1 to append.
        :return: This document.
        :raises AssertionError: If the index is outside the supported range.
        """
        if index == -1:
            return self.append_page(page)
        if index == self.get_number_of_pages():
            return self.append_page(page)

        # check the index
        assert (
            0 <= index < self.get_number_of_pages()
        ), f"Page index {index} is out of range."

        # traverse the page-tree to insert the Page
        page_id_to_parent: typing.Dict[int, PDFType] = {}
        page_nr_to_page: typing.Dict[int, PDFType] = {}
        todo: typing.List[PDFType] = [self["Trailer"]["Root"]["Pages"]]
        while len(todo) > 0:
            n: PDFType = todo.pop()
            # thing has kids
            if isinstance(n, dict) and ("Kids" in n):
                for k in n["Kids"]:  # type: ignore[union-attr]
                    todo = [k] + todo
                    page_id_to_parent[id(k)] = n
            # thing is a Page
            if isinstance(n, Page):
                page_nr_to_page[len(page_nr_to_page)] = n
                continue

        # determine where to insert (in the lowest level page-tree)
        # fmt: off
        prev_page_at_index = page_nr_to_page[index]
        parent = page_id_to_parent[id(page_nr_to_page[index])]
        index_in_kids: int = next(iter([(i, parent['Kids'][i]) for i in range(0, len(parent['Kids'])) if parent['Kids'][i] == prev_page_at_index]))[0] # type: ignore[arg-type, call-overload, index]
        # fmt: on

        # insert, change count
        parent["Kids"].insert(index_in_kids, page)  # type: ignore[call-overload, index, union-attr]
        parent["Count"] += 1  # type: ignore[call-overload, index, operator]

        # propagate up
        while id(parent) in page_id_to_parent and ("Count" in parent):  # type: ignore[operator]
            parent = page_id_to_parent[id(parent)]
            parent["Count"] += 1  # type: ignore[call-overload, index, operator]

        # return
        return self

    def pop_page(self, index: int) -> Document:
        """Remove a page from the page tree and return this document.

        :param index: A zero-based index, or -1 for the last page.
        :raises AssertionError: If the index is outside the supported range.
        """
        if index == -1:
            index = self.get_number_of_pages() - 1

        # check the index
        assert (
            0 <= index < self.get_number_of_pages()
        ), f"Page index {index} is out of range."

        # traverse the page-tree to remove the Page
        page_id_to_parent: typing.Dict[int, PDFType] = {}
        page_nr_to_page: typing.Dict[int, PDFType] = {}
        todo: typing.List[PDFType] = [self["Trailer"]["Root"]["Pages"]]
        while len(todo) > 0:
            n: PDFType = todo.pop()
            # thing has kids
            if isinstance(n, dict) and ("Kids" in n):
                for k in n["Kids"]:  # type: ignore[union-attr]
                    todo = [k] + todo
                    page_id_to_parent[id(k)] = n
            # thing is a Page
            if isinstance(n, Page):
                page_nr_to_page[len(page_nr_to_page)] = n
                continue

        # determine where to remove (in the lowest level page-tree)
        # fmt: off
        prev_page_at_index = page_nr_to_page[index]
        parent = page_id_to_parent[id(page_nr_to_page[index])]
        index_in_kids: int = next(iter([(i, parent['Kids'][i]) for i in range(0, len(parent['Kids'])) if parent['Kids'][i] == prev_page_at_index]))[0] # type: ignore[arg-type, call-overload, index]
        # fmt: on

        # delete
        del parent["Kids"][index_in_kids]  # type: ignore[arg-type, call-overload, index, union-attr]
        parent["Count"] -= 1  # type: ignore[call-overload, index, operator]

        # propagate up
        while id(parent) in page_id_to_parent and ("Count" in parent):  # type: ignore[operator]
            parent = page_id_to_parent[id(parent)]
            parent["Count"] -= 1  # type: ignore[call-overload, index, operator]

        # return
        return self

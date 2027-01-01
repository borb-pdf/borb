import typing

from borb.pdf import (
    Chunk,
    Document,
    FixedColumnWidthTable,
    GetTables,
    Page,
    Paragraph,
    Pipeline,
    SingleColumnLayout,
    Source,
    Table,
)
from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts
from borb.pdf.toolkit.sink.get_tables import ExtractedTable
from tests.test_case import TestCase


class TestGetTables(TestCase):

    @staticmethod
    def __extract(
        document: Document, filename: str
    ) -> typing.Dict[int, typing.List[ExtractedTable]]:
        TestCase.write(what=document, where_to=filename)
        reopened = TestCase.read(filename)
        assert reopened is not None
        return Pipeline([Source(), GetTables()]).process(reopened)

    @staticmethod
    def __table() -> Table:
        return (
            FixedColumnWidthTable(number_of_columns=2, number_of_rows=2)
            .append_layout_element(Paragraph("Product name"))
            .append_layout_element(Paragraph("Quantity"))
            .append_layout_element(Paragraph("Coffee beans"))
            .append_layout_element(Paragraph("12"))
            .set_padding_on_all_cells(5, 5, 5, 5)
        )

    def test_extract_closed_grid(self) -> None:
        document = Document()
        page = Page()
        document.append_page(page)
        layout = SingleColumnLayout(page)
        layout.append_layout_element(Paragraph("Inventory report"))
        layout.append_layout_element(self.__table())
        layout.append_layout_element(Paragraph("End of report"))

        tables = self.__extract(document, "test_extract_closed_grid.pdf")
        self.assertEqual(len(tables[0]), 1)
        table = tables[0][0]
        self.assertEqual((table["number_of_rows"], table["number_of_columns"]), (2, 2))
        self.assertEqual(
            [cell["text"] for cell in table["cells"]],
            ["Product name", "Quantity", "Coffee beans", "12"],
        )
        self.assertEqual(
            [
                (cell["row"], cell["column"], cell["row_span"], cell["column_span"])
                for cell in table["cells"]
            ],
            [(0, 0, 1, 1), (0, 1, 1, 1), (1, 0, 1, 1), (1, 1, 1, 1)],
        )
        x, y, w, h = table["bounding_box"]
        first = table["cells"][0]["bounding_box"]
        last = table["cells"][-1]["bounding_box"]
        self.assertEqual((first[0], first[1] + first[3]), (x, y + h))
        self.assertEqual((last[0] + last[2], last[1]), (x + w, y))

    def test_extract_merged_cells(self) -> None:
        document = Document()
        page = Page()
        document.append_page(page)
        table = FixedColumnWidthTable(number_of_columns=3, number_of_rows=3)
        table.append_layout_element(
            Table.TableCell(Paragraph("Merged heading"), column_span=2, row_span=2)
        )
        for value in ("A", "B", "C", "D", "E"):
            table.append_layout_element(Chunk(value))
        table.set_padding_on_all_cells(5, 5, 5, 5)
        SingleColumnLayout(page).append_layout_element(table)

        tables = self.__extract(document, "test_extract_merged_cells.pdf")
        self.assertEqual(len(tables[0]), 1)
        result = tables[0][0]
        self.assertEqual(
            (result["number_of_rows"], result["number_of_columns"]), (3, 3)
        )
        self.assertEqual(
            [
                (
                    cell["row"],
                    cell["column"],
                    cell["row_span"],
                    cell["column_span"],
                    cell["text"],
                )
                for cell in result["cells"]
            ],
            [
                (0, 0, 2, 2, "Merged heading"),
                (0, 2, 1, 1, "A"),
                (1, 2, 1, 1, "B"),
                (2, 0, 1, 1, "C"),
                (2, 1, 1, 1, "D"),
                (2, 2, 1, 1, "E"),
            ],
        )

    def test_extract_multiple_tables_and_pages(self) -> None:
        document = Document()
        for page_number in range(3):
            page = Page()
            document.append_page(page)
            layout = SingleColumnLayout(page)
            if page_number == 1:
                layout.append_layout_element(Paragraph("No table on this page"))
                continue
            layout.append_layout_element(self.__table())
            layout.append_layout_element(Paragraph("Separate tables"))
            layout.append_layout_element(self.__table())

        tables = self.__extract(document, "test_extract_multiple_tables_and_pages.pdf")
        self.assertEqual(
            {page: len(items) for page, items in tables.items()}, {0: 2, 1: 0, 2: 2}
        )
        for page_number in (0, 2):
            first, second = tables[page_number]
            self.assertGreater(first["bounding_box"][1], second["bounding_box"][1])
            self.assertEqual(first["cells"][0]["text"], "Product name")
            self.assertEqual(second["cells"][0]["text"], "Product name")

    def test_extract_separate_row_and_column_spans(self) -> None:
        document = Document()
        page = Page()
        document.append_page(page)
        table = FixedColumnWidthTable(number_of_columns=3, number_of_rows=3)
        table.append_layout_element(Table.TableCell(Paragraph("Header"), column_span=3))
        table.append_layout_element(Table.TableCell(Paragraph("Group"), row_span=2))
        for value in ("A", "B", "C", "D"):
            table.append_layout_element(Chunk(value))
        table.set_padding_on_all_cells(5, 5, 5, 5)
        SingleColumnLayout(page).append_layout_element(table)

        tables = self.__extract(
            document, "test_extract_separate_row_and_column_spans.pdf"
        )
        self.assertEqual(len(tables[0]), 1)
        result = tables[0][0]
        self.assertEqual(
            (result["number_of_rows"], result["number_of_columns"]), (3, 3)
        )
        self.assertEqual(
            [
                (
                    cell["row"],
                    cell["column"],
                    cell["row_span"],
                    cell["column_span"],
                    cell["text"],
                )
                for cell in result["cells"]
            ],
            [
                (0, 0, 1, 3, "Header"),
                (1, 0, 2, 1, "Group"),
                (1, 1, 1, 1, "A"),
                (1, 2, 1, 1, "B"),
                (2, 1, 1, 1, "C"),
                (2, 2, 1, 1, "D"),
            ],
        )

    def test_extract_side_by_side_tables_with_cross_cell_text(self) -> None:
        document = Document()
        page = Page()
        document.append_page(page)
        page["Contents"]["DecodedBytes"] = (
            b"50 600 200 50 re S 150 600 m 150 650 l S\n"
            b"300 600 200 50 re S 400 600 m 400 650 l S\n"
            b"BT /F1 12 Tf 100 Tc 60 625 Td (AB) Tj ET\n"
            b"BT /F1 12 Tf 0 Tc 310 625 Td (C) Tj ET\n"
            b"BT /F1 12 Tf 410 625 Td (D) Tj ET\n"
        )
        page["Resources"] = {"Font": {"F1": Standard14Fonts.get("Helvetica")}}
        tables = self.__extract(
            document, "test_extract_side_by_side_tables_with_cross_cell_text.pdf"
        )
        self.assertEqual(len(tables[0]), 2)
        first, second = tables[0]
        self.assertEqual(first["bounding_box"], (50, 600, 200, 50))
        self.assertEqual(second["bounding_box"], (300, 600, 200, 50))
        self.assertEqual([cell["text"] for cell in first["cells"]], ["A", "B"])
        self.assertEqual([cell["text"] for cell in second["cells"]], ["C", "D"])

    def test_extract_split_and_filled_rules(self) -> None:
        # An independently described PDF grid: no borb Table is involved.
        document = Document()
        page = Page()
        document.append_page(page)
        page["Contents"]["DecodedBytes"] = (
            b"0.5 w 50 600 200 100 re S\n"
            b"150 600 m 150.4 649.8 l S\n"
            b"150.5 650.2 m 150 700 l S\n"
            b"50 649.75 200 0.5 re f\n"
            b"25 600 m 50 600 l S\n"
            b"50 570 m 250 570 l S\n"
            b"BT /F1 12 Tf 60 675 Td (Top left) Tj ET\n"
            b"BT /F1 12 Tf 160 675 Td (Top right) Tj ET\n"
            b"BT /F1 12 Tf 60 625 Td (Bottom left) Tj ET\n"
            b"BT /F1 12 Tf 60 610 Td (Second line) Tj ET\n"
        )
        page["Resources"] = {"Font": {"F1": Standard14Fonts.get("Helvetica")}}

        tables = self.__extract(document, "test_extract_split_and_filled_rules.pdf")
        self.assertEqual(len(tables[0]), 1)
        table = tables[0][0]
        self.assertEqual((table["number_of_rows"], table["number_of_columns"]), (2, 2))
        self.assertEqual(table["bounding_box"], (50, 600, 200, 100))
        self.assertEqual(
            [cell["text"] for cell in table["cells"]],
            ["Top left", "Top right", "Bottom left\nSecond line", ""],
        )

    def test_ignore_open_and_non_rectangular_grids(self) -> None:
        document = Document()
        page = Page()
        document.append_page(page)
        page["Contents"]["DecodedBytes"] = (
            # Axes and a decorative rectangle are not tables.
            b"40 500 m 40 700 l 180 700 l S\n"
            b"40 400 140 50 re S\n"
            # These missing separators would create an L-shaped cell.
            b"250 600 200 100 re S\n"
            b"350 650 m 350 700 l S\n"
            b"350 650 m 450 650 l S\n"
            # A partly drawn separator is not reliably a merged cell.
            b"250 400 200 100 re S\n"
            b"350 400 m 350 500 l S\n"
            b"250 450 m 375 450 l S\n"
        )
        tables = self.__extract(
            document, "test_ignore_open_and_non_rectangular_grids.pdf"
        )
        self.assertEqual(tables, {0: []})

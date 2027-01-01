from borb.pdf.color.x11_color import X11Color
from borb.pdf.document import Document
from borb.pdf.layout_element.table.fixed_column_width_table import FixedColumnWidthTable
from borb.pdf.layout_element.table.table import Table
from borb.pdf.layout_element.text.chunk import Chunk
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestTableCellPadding(TestCase):

    def test_table_cell_asymmetric_padding(self) -> None:
        d: Document = Document()
        p: Page = Page(width_in_points=300, height_in_points=240)
        d.append_page(p)

        top: Chunk = Chunk("More top padding", font_size=12)
        bottom: Chunk = Chunk("More bottom padding", font_size=12)
        first: Table.TableCell = Table.TableCell(
            top,
            background_color=X11Color.LIGHT_BLUE,
            padding_left=8,
            padding_right=6,
            padding_top=20,
            padding_bottom=4,
        )
        second: Table.TableCell = Table.TableCell(
            bottom,
            background_color=X11Color.LIGHT_GREEN,
            padding_left=8,
            padding_right=6,
            padding_top=4,
            padding_bottom=20,
        )
        table: Table = (
            FixedColumnWidthTable(number_of_columns=1, number_of_rows=2)
            .append_layout_element(first)
            .append_layout_element(second)
        )
        self.assertEqual(table.get_size((220, 160)), (220, 72))
        table.paint(available_space=(40, 40, 220, 160), page=p)

        top_width: int = top.get_size((206, 12))[0]
        bottom_width: int = bottom.get_size((206, 12))[0]
        self.assertEqual(top.get_previous_paint_box(), (48, 168, top_width, 12))
        self.assertEqual(bottom.get_previous_paint_box(), (48, 148, bottom_width, 12))
        self.assertEqual(first.get_previous_paint_box(), (40, 164, top_width + 14, 36))
        self.assertEqual(
            second.get_previous_paint_box(), (40, 128, bottom_width + 14, 36)
        )

        TestCase.write(what=d, where_to="test_table_cell_asymmetric_padding.pdf")

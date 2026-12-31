import math
import typing

from borb.pdf import (
    Document,
    FixedColumnWidthTable,
    LayoutElement,
    Page,
    Paragraph,
    SingleColumnLayout,
    Sparkline,
    X11Color,
)
from tests.test_case import TestCase


class TestSparkline(TestCase):

    def test_sparkline(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)

        # Ascending, descending, mixed, constant, single-value and extreme data.
        series: typing.List[typing.Sequence[float]] = [
            [1, 2, 3, 5, 8, 13],
            [10, 9, 8, 2, 2, 1],
            [-3.5, 3, -1.2, 5, 2],
            [4, 4, 4, 4],
            [2],
            [-1e308, 0, 1e308],
        ]
        for i, values in enumerate(series):
            sparkline = Sparkline(values=values, size=(140, 50))
            space: typing.Tuple[int, int, int, int] = (59, 680 - i * 95, 140, 50)
            sparkline.paint(available_space=space, page=p)
            self.assertEqual(sparkline.get_size((100, 100)), (140, 50))
            self.assertEqual(sparkline.get_previous_paint_box(), space)

        # The content is native paths, not an image.
        decoded_bytes: bytes = p["Contents"]["DecodedBytes"]
        self.assertNotIn(b" Do", decoded_bytes)
        self.assertEqual(decoded_bytes.count(b"q\n"), decoded_bytes.count(b"Q\n"))
        self.assertEqual(decoded_bytes.count(b"S\n"), 11)
        rgb = X11Color.PRUSSIAN_BLUE.to_rgb_color()
        default_stroke = (
            f"{rgb.get_red() / 255:.7f} {rgb.get_green() / 255:.7f} "
            f"{rgb.get_blue() / 255:.7f} RG\n"
        ).encode("ascii")
        self.assertEqual(decoded_bytes.count(default_stroke), len(series))
        self.assertNotIn(b"f\n", decoded_bytes)
        TestCase.write(what=d, where_to="test_sparkline.pdf")

    def test_sparkline_stroke_and_fill_color(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        for i, color in enumerate(
            [X11Color.DARK_CYAN, X11Color.DARK_SLATE_BLUE, X11Color.BLACK]
        ):
            Sparkline(
                values=[2, 3, 1, 5, 4, 6],
                size=(160, 48),
                line_width=1.5 + i,
                fill_color=X11Color.LIGHT_STEEL_BLUE,
                stroke_color=color,
            ).paint(available_space=(59, 600 - 80 * i, 160, 48), page=p)
        self.assertEqual(p["Contents"]["DecodedBytes"].count(b"f\n"), 3)
        TestCase.write(what=d, where_to="test_sparkline_stroke_and_fill_color.pdf")

    def test_sparkline_in_table(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        layout = SingleColumnLayout(p)
        table = FixedColumnWidthTable(
            number_of_rows=3, number_of_columns=2, column_widths=[120, 130]
        )
        for label, values in [
            ("Revenue", [2, 1, 3, 4, 2, 6]),
            ("Customers", [5, 7, 5, 8, 7, 9]),
            ("Churn", [12, 9, 10, 6, 5, 2]),
        ]:
            table.append_layout_element(Paragraph(label))
            table.append_layout_element(
                Sparkline(values=values, size=(80, 20), stroke_color=X11Color.DARK_CYAN)
            )
        table.set_padding_on_all_cells(
            padding_bottom=5, padding_left=5, padding_right=5, padding_top=5
        )
        layout.append_layout_element(table)
        self.assertEqual(d.get_number_of_pages(), 1)
        TestCase.write(what=d, where_to="test_sparkline_in_table.pdf")

    def test_sparkline_invalid_values(self) -> None:
        for values in [[], [math.nan], [1, math.inf], [-math.inf]]:
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    Sparkline(values=values)
        for size in [(0, 10), (10, -1)]:
            with self.subTest(size=size):
                with self.assertRaises(ValueError):
                    Sparkline(values=[1], size=size)
        for line_width in [0, -1, math.inf, math.nan, 13]:
            with self.subTest(line_width=line_width):
                with self.assertRaises(ValueError):
                    Sparkline(values=[1], line_width=line_width)

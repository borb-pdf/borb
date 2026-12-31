from borb.pdf import Document, LayoutElement, Page, Sparkline, X11Color
from tests.test_case import TestCase


class TestSparklinePadding(TestCase):

    def test_sparkline_padding(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)

        sparkline = Sparkline(
            values=[2, 5, 1, 6, 8],
            size=(100, 40),
            padding_bottom=3,
            padding_left=7,
            padding_right=11,
            padding_top=19,
            border_color=X11Color.BLACK,
            border_width_bottom=1,
            border_width_left=1,
            border_width_right=1,
            border_width_top=1,
            background_color=X11Color.LIGHT_GRAY,
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        )
        self.assertEqual(sparkline.get_size((250, 300)), (118, 62))
        self.assertIsNone(sparkline.get_previous_paint_box())
        sparkline.paint(available_space=(50, 100, 250, 300), page=p)
        self.assertEqual(sparkline.get_previous_paint_box(), (182, 100, 118, 62))

        # The lower-left of the padded plot is (189, 103).
        self.assertIn(b"190.0000000", p["Contents"]["DecodedBytes"])
        self.assertIn(b"288.0000000", p["Contents"]["DecodedBytes"])
        TestCase.write(what=d, where_to="test_sparkline_padding.pdf")

    def test_sparkline_padding_left(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        sparkline = Sparkline(
            values=[1, 4, 2, 5],
            size=(100, 50),
            padding_left=40,
            background_color=X11Color.LIGHT_GRAY,
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        )
        self.assertEqual(sparkline.get_size((440, 600)), (140, 50))
        sparkline.paint(available_space=(60, 100, 440, 600), page=p)
        self.assertEqual(sparkline.get_previous_paint_box(), (60, 650, 140, 50))
        self.assertIn(b"101.0000000 651.0000000 m", p["Contents"]["DecodedBytes"])
        TestCase.write(what=d, where_to="test_sparkline_padding_left.pdf")

    def test_sparkline_padding_top(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        sparkline = Sparkline(
            values=[1, 4, 2, 5],
            size=(100, 50),
            padding_top=40,
            background_color=X11Color.LIGHT_GRAY,
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        )
        self.assertEqual(sparkline.get_size((440, 600)), (100, 90))
        sparkline.paint(available_space=(60, 100, 440, 600), page=p)
        self.assertEqual(sparkline.get_previous_paint_box(), (60, 610, 100, 90))
        self.assertIn(b"61.0000000 611.0000000 m", p["Contents"]["DecodedBytes"])
        TestCase.write(what=d, where_to="test_sparkline_padding_top.pdf")

    def test_sparkline_padding_right(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        sparkline = Sparkline(
            values=[1, 4, 2, 5],
            size=(100, 50),
            padding_right=40,
            background_color=X11Color.LIGHT_GRAY,
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        )
        self.assertEqual(sparkline.get_size((440, 600)), (140, 50))
        sparkline.paint(available_space=(60, 100, 440, 600), page=p)
        self.assertEqual(sparkline.get_previous_paint_box(), (360, 100, 140, 50))
        self.assertIn(b"361.0000000 101.0000000 m", p["Contents"]["DecodedBytes"])
        TestCase.write(what=d, where_to="test_sparkline_padding_right.pdf")

    def test_sparkline_padding_bottom(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        sparkline = Sparkline(
            values=[1, 4, 2, 5],
            size=(100, 50),
            padding_bottom=40,
            background_color=X11Color.LIGHT_GRAY,
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        )
        self.assertEqual(sparkline.get_size((440, 600)), (100, 90))
        sparkline.paint(available_space=(60, 100, 440, 600), page=p)
        self.assertEqual(sparkline.get_previous_paint_box(), (400, 100, 100, 90))
        self.assertIn(b"401.0000000 141.0000000 m", p["Contents"]["DecodedBytes"])
        TestCase.write(what=d, where_to="test_sparkline_padding_bottom.pdf")

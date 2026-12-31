from borb.pdf import Document, Page, SingleColumnLayout, Sparkline, X11Color
from tests.test_case import TestCase


class TestSparklineMargin(TestCase):

    def test_sparkline_margins(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        layout = SingleColumnLayout(p)

        first = Sparkline(
            values=[1, 3, 2, 5],
            background_color=X11Color.LIGHT_GRAY,
            margin_bottom=40,
            margin_left=20,
            margin_right=30,
            margin_top=10,
            size=(150, 50),
        )
        second = Sparkline(
            values=[5, 3, 4, 1],
            background_color=X11Color.LIGHT_GRAY,
            margin_top=25,
            margin_bottom=10,
            size=(150, 50),
        )
        third = Sparkline(
            values=[3, 2, 5, 4],
            background_color=X11Color.LIGHT_GRAY,
            margin_top=60,
            size=(150, 50),
        )
        self.assertEqual(first.get_margin_bottom(), 40)
        self.assertEqual(first.get_margin_left(), 20)
        self.assertEqual(first.get_margin_right(), 30)
        self.assertEqual(first.get_margin_top(), 10)
        self.assertEqual(first.get_size((440, 600)), (150, 50))

        for sparkline in [first, second, third]:
            layout.append_layout_element(sparkline)

        box_0 = first.get_previous_paint_box()
        box_1 = second.get_previous_paint_box()
        box_2 = third.get_previous_paint_box()
        assert box_0 is not None
        assert box_1 is not None
        assert box_2 is not None
        self.assertEqual(box_0[1] - (box_1[1] + box_1[3]), 40)
        self.assertEqual(box_1[1] - (box_2[1] + box_2[3]), 60)
        self.assertEqual(d.get_number_of_pages(), 1)
        TestCase.write(what=d, where_to="test_sparkline_margins.pdf")

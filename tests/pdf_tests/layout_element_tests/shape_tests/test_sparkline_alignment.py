from borb.pdf import Document, LayoutElement, Page, Sparkline, X11Color
from tests.test_case import TestCase


class TestSparklineAlignment(TestCase):

    def __test_alignment(
        self,
        horizontal_alignment: LayoutElement.HorizontalAlignment,
        vertical_alignment: LayoutElement.VerticalAlignment,
        expected_box: tuple[int, int, int, int],
        filename: str,
    ) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        sparkline = Sparkline(
            values=[1, 4, 3, 7],
            size=(60, 30),
            horizontal_alignment=horizontal_alignment,
            vertical_alignment=vertical_alignment,
            background_color=X11Color.LIGHT_GRAY,
        )
        sparkline.paint(available_space=(60, 100, 440, 600), page=p)
        self.assertEqual(sparkline.get_previous_paint_box(), expected_box)
        TestCase.write(what=d, where_to=filename)

    def test_sparkline_alignment_left_top(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.LEFT,
            LayoutElement.VerticalAlignment.TOP,
            (60, 670, 60, 30),
            "test_sparkline_alignment_left_top.pdf",
        )

    def test_sparkline_alignment_left_middle(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.LEFT,
            LayoutElement.VerticalAlignment.MIDDLE,
            (60, 385, 60, 30),
            "test_sparkline_alignment_left_middle.pdf",
        )

    def test_sparkline_alignment_left_bottom(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.LEFT,
            LayoutElement.VerticalAlignment.BOTTOM,
            (60, 100, 60, 30),
            "test_sparkline_alignment_left_bottom.pdf",
        )

    def test_sparkline_alignment_middle_top(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.MIDDLE,
            LayoutElement.VerticalAlignment.TOP,
            (250, 670, 60, 30),
            "test_sparkline_alignment_middle_top.pdf",
        )

    def test_sparkline_alignment_middle_middle(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.MIDDLE,
            LayoutElement.VerticalAlignment.MIDDLE,
            (250, 385, 60, 30),
            "test_sparkline_alignment_middle_middle.pdf",
        )

    def test_sparkline_alignment_middle_bottom(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.MIDDLE,
            LayoutElement.VerticalAlignment.BOTTOM,
            (250, 100, 60, 30),
            "test_sparkline_alignment_middle_bottom.pdf",
        )

    def test_sparkline_alignment_right_top(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.RIGHT,
            LayoutElement.VerticalAlignment.TOP,
            (440, 670, 60, 30),
            "test_sparkline_alignment_right_top.pdf",
        )

    def test_sparkline_alignment_right_middle(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.RIGHT,
            LayoutElement.VerticalAlignment.MIDDLE,
            (440, 385, 60, 30),
            "test_sparkline_alignment_right_middle.pdf",
        )

    def test_sparkline_alignment_right_bottom(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.RIGHT,
            LayoutElement.VerticalAlignment.BOTTOM,
            (440, 100, 60, 30),
            "test_sparkline_alignment_right_bottom.pdf",
        )

from borb.pdf import Document, Page, Sparkline, X11Color
from tests.test_case import TestCase


class TestSparklineBackground(TestCase):

    def test_sparkline_background(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        Sparkline(
            values=[1, 3, 2, 5, 4, 6],
            size=(150, 50),
            background_color=X11Color.YELLOW_MUNSELL,
            padding_bottom=10,
            padding_left=10,
            padding_right=10,
            padding_top=10,
            fill_color=X11Color.LIGHT_STEEL_BLUE,
        ).paint(available_space=(60, 100, 440, 600), page=p)
        TestCase.write(what=d, where_to="test_sparkline_background.pdf")

from borb.pdf import Document, Page, Sparkline, X11Color
from tests.test_case import TestCase


class TestSparklineBorder(TestCase):

    def test_sparkline_borders_of_different_widths(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        Sparkline(
            values=[1, 3, 2, 5, 4, 6],
            size=(150, 50),
            border_color=X11Color.YELLOW_MUNSELL,
            border_width_top=1,
            border_width_right=2,
            border_width_bottom=3,
            border_width_left=4,
            padding_bottom=10,
            padding_left=10,
            padding_right=10,
            padding_top=10,
        ).paint(available_space=(60, 100, 440, 600), page=p)
        TestCase.write(
            what=d, where_to="test_sparkline_borders_of_different_widths.pdf"
        )

    def test_sparkline_rounded_borders(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        Sparkline(
            values=[1, 3, 2, 5, 4, 6],
            size=(150, 50),
            background_color=X11Color.LIGHT_GRAY,
            border_color=X11Color.DARK_GRAY,
            border_radius_top_left=15,
            border_radius_top_right=15,
            border_radius_bottom_left=15,
            border_radius_bottom_right=0,
            border_width_top=1,
            border_width_right=1,
            border_width_bottom=1,
            border_width_left=1,
            padding_bottom=15,
            padding_left=15,
            padding_right=15,
            padding_top=15,
        ).paint(available_space=(60, 100, 440, 600), page=p)
        TestCase.write(what=d, where_to="test_sparkline_rounded_borders.pdf")

    def test_sparkline_dashed_borders(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        Sparkline(
            values=[1, 3, 2, 5, 4, 6],
            size=(150, 50),
            border_color=X11Color.DARK_GRAY,
            border_dash_pattern=[5],
            border_dash_phase=2,
            border_width_top=2,
            border_width_right=2,
            border_width_bottom=2,
            border_width_left=2,
            padding_bottom=10,
            padding_left=10,
            padding_right=10,
            padding_top=10,
        ).paint(available_space=(60, 100, 440, 600), page=p)
        decoded_bytes: bytes = p["Contents"]["DecodedBytes"]
        # The dashed border must not affect the solid sparkline stroke.
        self.assertIn(b"[5] 2 d", decoded_bytes)
        self.assertIn(b"[] 0 d", decoded_bytes)
        self.assertLess(
            decoded_bytes.index(b"[5] 2 d"), decoded_bytes.rindex(b"[] 0 d")
        )
        TestCase.write(what=d, where_to="test_sparkline_dashed_borders.pdf")

from borb.pdf import ChunkWithURL, Document, Page, X11Color
from tests.test_case import TestCase


class TestChunkWithURLBorder(TestCase):

    def test_chunk_with_url_borders_of_different_widths(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        chunk = ChunkWithURL(
            "borb",
            "https://www.borbpdf.com/",
            font_color=X11Color.BLUE,
            border_color=X11Color.YELLOW_MUNSELL,
            border_width_top=1,
            border_width_right=2,
            border_width_bottom=3,
            border_width_left=4,
            padding_bottom=10,
            padding_left=10,
            padding_right=10,
            padding_top=10,
        )
        chunk.paint(available_space=(60, 100, 440, 600), page=p)
        self.assertEqual(p["Annots"][0]["Border"], [0, 0, 0])
        box = chunk.get_previous_paint_box()
        assert box is not None
        x, y, w, h = box
        self.assertEqual(p["Annots"][0]["Rect"], [x, y, x + w, y + h])
        TestCase.write(
            what=d, where_to="test_chunk_with_url_borders_of_different_widths.pdf"
        )

    def test_chunk_with_url_rounded_dashed_border(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        chunk = ChunkWithURL(
            "borb",
            "https://www.borbpdf.com/",
            font_color=X11Color.BLUE,
            border_color=X11Color.DARK_GRAY,
            background_color=X11Color.LIGHT_GRAY,
            border_dash_pattern=[5],
            border_dash_phase=2,
            border_radius_top_left=10,
            border_radius_top_right=10,
            border_radius_bottom_left=10,
            border_width_top=1,
            border_width_right=1,
            border_width_bottom=1,
            border_width_left=1,
            padding_bottom=10,
            padding_left=10,
            padding_right=10,
            padding_top=10,
        )
        chunk.paint(available_space=(60, 100, 440, 600), page=p)
        self.assertEqual(p["Annots"][0]["Border"], [0, 0, 0])
        box = chunk.get_previous_paint_box()
        assert box is not None
        x, y, w, h = box
        self.assertEqual(p["Annots"][0]["Rect"], [x, y, x + w, y + h])
        self.assertIn(b"[5] 2 d", p["Contents"]["DecodedBytes"])
        TestCase.write(what=d, where_to="test_chunk_with_url_rounded_dashed_border.pdf")

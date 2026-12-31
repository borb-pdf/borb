from borb.pdf import ChunkWithURL, Document, Page, X11Color
from tests.test_case import TestCase


class TestChunkWithURLBackground(TestCase):

    def test_chunk_with_url_background(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        chunk = ChunkWithURL(
            "borb",
            "https://www.borbpdf.com/",
            font_color=X11Color.BLUE,
            background_color=X11Color.YELLOW_MUNSELL,
            padding_bottom=10,
            padding_left=10,
            padding_right=10,
            padding_top=10,
        )
        chunk.paint(available_space=(60, 100, 440, 600), page=p)
        box = chunk.get_previous_paint_box()
        assert box is not None
        x, y, w, h = box
        self.assertEqual(p["Annots"][0]["Rect"], [x, y, x + w, y + h])
        TestCase.write(what=d, where_to="test_chunk_with_url_background.pdf")

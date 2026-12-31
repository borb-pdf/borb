from borb.pdf import ChunkWithURL, Document, Page, SingleColumnLayout, X11Color
from tests.test_case import TestCase


class TestChunkWithURLMargin(TestCase):

    def test_chunk_with_url_margins(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        layout = SingleColumnLayout(p)
        first = ChunkWithURL(
            "borb",
            "https://www.borbpdf.com/",
            font_color=X11Color.BLUE,
            margin_bottom=40,
            margin_left=20,
            margin_right=30,
        )
        second = ChunkWithURL(
            "Examples",
            "https://www.borbpdf.com/",
            font_color=X11Color.BLUE,
            margin_top=25,
        )
        self.assertEqual(first.get_margin_left(), 20)
        self.assertEqual(first.get_margin_right(), 30)
        layout.append_layout_element(first)
        layout.append_layout_element(second)
        box_0 = first.get_previous_paint_box()
        box_1 = second.get_previous_paint_box()
        assert box_0 is not None
        assert box_1 is not None
        self.assertEqual(box_0[1] - (box_1[1] + box_1[3]), 40)
        for box, annotation in zip([box_0, box_1], p["Annots"]):
            x, y, w, h = box
            self.assertEqual(annotation["Rect"], [x, y, x + w, y + h])
        TestCase.write(what=d, where_to="test_chunk_with_url_margins.pdf")

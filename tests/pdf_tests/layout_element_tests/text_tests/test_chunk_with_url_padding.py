from borb.pdf import ChunkWithURL, Document, LayoutElement, Page, X11Color
from tests.test_case import TestCase


class TestChunkWithURLPadding(TestCase):

    def test_chunk_with_url_padding_left(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        chunk = ChunkWithURL(
            "borb",
            "https://www.borbpdf.com/",
            font_color=X11Color.BLUE,
            background_color=X11Color.LIGHT_GRAY,
            padding_left=40,
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        )
        chunk.paint(available_space=(60, 100, 440, 600), page=p)
        box = chunk.get_previous_paint_box()
        assert box is not None
        x, y, w, h = box
        self.assertEqual(p["Annots"][0]["Rect"], [x, y, x + w, y + h])
        plain_w, plain_h = ChunkWithURL("borb", "https://www.borbpdf.com/").get_size(
            (440, 600)
        )
        self.assertEqual((w, h), (plain_w + 40, plain_h + 0))
        TestCase.write(what=d, where_to="test_chunk_with_url_padding_left.pdf")

    def test_chunk_with_url_padding_top(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        chunk = ChunkWithURL(
            "borb",
            "https://www.borbpdf.com/",
            font_color=X11Color.BLUE,
            background_color=X11Color.LIGHT_GRAY,
            padding_top=40,
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        )
        chunk.paint(available_space=(60, 100, 440, 600), page=p)
        box = chunk.get_previous_paint_box()
        assert box is not None
        x, y, w, h = box
        self.assertEqual(p["Annots"][0]["Rect"], [x, y, x + w, y + h])
        plain_w, plain_h = ChunkWithURL("borb", "https://www.borbpdf.com/").get_size(
            (440, 600)
        )
        self.assertEqual((w, h), (plain_w + 0, plain_h + 40))
        TestCase.write(what=d, where_to="test_chunk_with_url_padding_top.pdf")

    def test_chunk_with_url_padding_right(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        chunk = ChunkWithURL(
            "borb",
            "https://www.borbpdf.com/",
            font_color=X11Color.BLUE,
            background_color=X11Color.LIGHT_GRAY,
            padding_right=40,
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        )
        chunk.paint(available_space=(60, 100, 440, 600), page=p)
        box = chunk.get_previous_paint_box()
        assert box is not None
        x, y, w, h = box
        self.assertEqual(p["Annots"][0]["Rect"], [x, y, x + w, y + h])
        plain_w, plain_h = ChunkWithURL("borb", "https://www.borbpdf.com/").get_size(
            (440, 600)
        )
        self.assertEqual((w, h), (plain_w + 40, plain_h + 0))
        TestCase.write(what=d, where_to="test_chunk_with_url_padding_right.pdf")

    def test_chunk_with_url_padding_bottom(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        chunk = ChunkWithURL(
            "borb",
            "https://www.borbpdf.com/",
            font_color=X11Color.BLUE,
            background_color=X11Color.LIGHT_GRAY,
            padding_bottom=40,
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        )
        chunk.paint(available_space=(60, 100, 440, 600), page=p)
        box = chunk.get_previous_paint_box()
        assert box is not None
        x, y, w, h = box
        self.assertEqual(p["Annots"][0]["Rect"], [x, y, x + w, y + h])
        plain_w, plain_h = ChunkWithURL("borb", "https://www.borbpdf.com/").get_size(
            (440, 600)
        )
        self.assertEqual((w, h), (plain_w + 0, plain_h + 40))
        TestCase.write(what=d, where_to="test_chunk_with_url_padding_bottom.pdf")

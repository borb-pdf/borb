from borb.pdf import ChunkWithURL, Document, LayoutElement, Page, X11Color
from tests.test_case import TestCase


class TestChunkWithURLAlignment(TestCase):

    def __test_alignment(
        self,
        horizontal_alignment: LayoutElement.HorizontalAlignment,
        vertical_alignment: LayoutElement.VerticalAlignment,
        filename: str,
    ) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        box = (60, 100, 440, 600)
        uri = "https://www.borbpdf.com/"
        chunk = ChunkWithURL(
            "borb",
            uri,
            font_color=X11Color.BLUE,
            horizontal_alignment=horizontal_alignment,
            vertical_alignment=vertical_alignment,
        )
        chunk.paint(available_space=box, page=p)
        previous = chunk.get_previous_paint_box()
        assert previous is not None
        x, y, w, h = previous
        self.assertEqual(chunk.get_size((box[2], box[3])), (w, h))
        self.assertEqual(
            x,
            box[0]
            + (0, (box[2] - w) // 2, box[2] - w)[
                list(LayoutElement.HorizontalAlignment).index(horizontal_alignment)
            ],
        )
        self.assertEqual(
            y,
            box[1]
            + (0, (box[3] - h) // 2, box[3] - h)[
                list(LayoutElement.VerticalAlignment).index(vertical_alignment)
            ],
        )
        self.assertEqual(len(p["Annots"]), 1)
        annotation = p["Annots"][0]
        self.assertEqual(annotation["Subtype"], "Link")
        self.assertEqual(annotation["A"]["S"], "URI")
        self.assertEqual(annotation["A"]["URI"], uri)
        self.assertEqual(annotation["Border"], [0, 0, 0])
        self.assertEqual(annotation["Rect"], [x, y, x + w, y + h])
        TestCase.write(what=d, where_to=filename)
        reopened = TestCase.read(filename)
        assert reopened is not None
        self.assertEqual(reopened.get_page(0)["Annots"][0]["A"]["URI"], uri)

    def test_chunk_with_url_alignment_left_top(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.LEFT,
            LayoutElement.VerticalAlignment.TOP,
            "test_chunk_with_url_alignment_left_top.pdf",
        )

    def test_chunk_with_url_alignment_left_middle(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.LEFT,
            LayoutElement.VerticalAlignment.MIDDLE,
            "test_chunk_with_url_alignment_left_middle.pdf",
        )

    def test_chunk_with_url_alignment_left_bottom(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.LEFT,
            LayoutElement.VerticalAlignment.BOTTOM,
            "test_chunk_with_url_alignment_left_bottom.pdf",
        )

    def test_chunk_with_url_alignment_middle_top(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.MIDDLE,
            LayoutElement.VerticalAlignment.TOP,
            "test_chunk_with_url_alignment_middle_top.pdf",
        )

    def test_chunk_with_url_alignment_middle_middle(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.MIDDLE,
            LayoutElement.VerticalAlignment.MIDDLE,
            "test_chunk_with_url_alignment_middle_middle.pdf",
        )

    def test_chunk_with_url_alignment_middle_bottom(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.MIDDLE,
            LayoutElement.VerticalAlignment.BOTTOM,
            "test_chunk_with_url_alignment_middle_bottom.pdf",
        )

    def test_chunk_with_url_alignment_right_top(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.RIGHT,
            LayoutElement.VerticalAlignment.TOP,
            "test_chunk_with_url_alignment_right_top.pdf",
        )

    def test_chunk_with_url_alignment_right_middle(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.RIGHT,
            LayoutElement.VerticalAlignment.MIDDLE,
            "test_chunk_with_url_alignment_right_middle.pdf",
        )

    def test_chunk_with_url_alignment_right_bottom(self) -> None:
        self.__test_alignment(
            LayoutElement.HorizontalAlignment.RIGHT,
            LayoutElement.VerticalAlignment.BOTTOM,
            "test_chunk_with_url_alignment_right_bottom.pdf",
        )

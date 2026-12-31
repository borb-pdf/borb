import re

from borb.pdf import (
    Chunk,
    ChunkWithURL,
    Document,
    Emoji,
    HeterogeneousParagraph,
    Page,
    SingleColumnLayout,
    X11Color,
)
from borb.pdf.primitives import hexstr
from tests.test_case import TestCase


class TestChunkWithURL(TestCase):

    def test_chunk_with_url_styling(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        layout = SingleColumnLayout(p)
        link = ChunkWithURL(
            "borb PDF",
            "https://www.borbpdf.com/",
            background_color=X11Color.YELLOW_MUNSELL,
            border_color=X11Color.RED,
            border_dash_pattern=[3, 2],
            border_radius_bottom_left=3,
            border_radius_top_right=3,
            border_width_bottom=1,
            border_width_left=1,
            border_width_right=1,
            border_width_top=1,
            character_spacing=0.1,
            font="Helvetica-Bold",
            font_color=X11Color.BLUE,
            font_size=20,
            margin_bottom=10,
            margin_left=20,
            margin_right=30,
            margin_top=40,
            padding_bottom=3,
            padding_left=6,
            padding_right=9,
            padding_top=12,
            word_spacing=0.2,
        )
        # The link is a Chunk: annotation creation does not change its size.
        chunk = Chunk(
            "borb PDF",
            background_color=X11Color.YELLOW_MUNSELL,
            border_color=X11Color.RED,
            border_dash_pattern=[3, 2],
            border_radius_bottom_left=3,
            border_radius_top_right=3,
            border_width_bottom=1,
            border_width_left=1,
            border_width_right=1,
            border_width_top=1,
            character_spacing=0.1,
            font="Helvetica-Bold",
            font_color=X11Color.BLUE,
            font_size=20,
            margin_bottom=10,
            margin_left=20,
            margin_right=30,
            margin_top=40,
            padding_bottom=3,
            padding_left=6,
            padding_right=9,
            padding_top=12,
            word_spacing=0.2,
        )
        self.assertEqual(link.get_size((500, 500)), chunk.get_size((500, 500)))
        layout.append_layout_element(link)
        previous = link.get_previous_paint_box()
        assert previous is not None
        x, y, w, h = previous
        self.assertEqual(p["Annots"][0]["Rect"], [x, y, x + w, y + h])
        layout.append_layout_element(chunk)

        self.assertEqual(len(p["Annots"]), 1)
        TestCase.write(what=d, where_to="test_chunk_with_url_styling.pdf")

    def test_chunk_with_url_wrapped(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        url = "https://example.com/a)?x=1&y=%28two%29"
        paragraph = HeterogeneousParagraph(
            chunks=[
                Chunk("See "),
                ChunkWithURL(
                    "the borb documentation for examples and recipes",
                    url,
                    font_color=X11Color.BLUE,
                ),
                Chunk(" before starting."),
            ],
        )
        paragraph.paint(available_space=(50, 50, 125, 700), page=p)
        # Each painted fragment is linked, but neither surrounding text run is.
        annotations = p["Annots"]
        self.assertGreater(len(annotations), 1)
        self.assertGreater(len({a["Rect"][1] for a in annotations}), 1)
        for annotation in annotations:
            self.assertEqual(annotation["Subtype"], "Link")
            self.assertEqual(annotation["A"]["S"], "URI")
            rect = annotation["Rect"]
            self.assertGreater(rect[2], rect[0])
            self.assertGreater(rect[3], rect[1])

        TestCase.write(what=d, where_to="test_chunk_with_url_wrapped.pdf")
        reopened = TestCase.read("test_chunk_with_url_wrapped.pdf")
        assert reopened is not None
        self.assertEqual(len(reopened.get_page(0)["Annots"]), len(annotations))
        for annotation in reopened.get_page(0)["Annots"]:
            uri = annotation["A"]["URI"]
            if isinstance(uri, hexstr):
                uri = uri.to_bytes().decode("ascii")
            self.assertEqual(uri, url)

    def test_chunk_with_url_wrapped_with_emoji(self) -> None:
        p = Page(width_in_points=300, height_in_points=300)
        d = Document().append_page(p)
        layout = SingleColumnLayout(p, margin_left=65, margin_right=65)
        url = "https://example.com/café"
        link = ChunkWithURL(
            "Read the documentation for examples and recipes",
            url,
            font_color=X11Color.BLUE,
            font_size=16,
        )
        original_text = link.get_text()
        original_size = link.get_size((500, 500))
        paragraph = HeterogeneousParagraph(
            chunks=[Emoji.BORB, Chunk(" "), link, Chunk(" "), Emoji.ROCKET]
        )
        layout.append_layout_element(paragraph)

        annotations = p["Annots"]
        # Both words and interior whitespace can be separate painted fragments.
        self.assertGreaterEqual(len(annotations), len(original_text.split()))
        self.assertLessEqual(len(annotations), 2 * len(original_text.split()) - 1)
        self.assertGreater(len({a["Rect"][1] for a in annotations}), 1)
        self.assertEqual(link.get_text(), original_text)
        self.assertEqual(link.get_size((500, 500)), original_size)
        self.assertEqual(len(p["Resources"]["XObject"]), 2)
        # Neither adjacent emoji is part of any link rectangle.
        image_positions = re.findall(
            rb"12 0 0 12 ([-0-9.]+) ([-0-9.]+) cm",
            p["Contents"]["DecodedBytes"],
        )
        self.assertEqual(len(image_positions), 2)
        for image_x, image_y in image_positions:
            x, y = float(image_x), float(image_y)
            for annotation in annotations:
                a, b, c, e = annotation["Rect"]
                self.assertTrue(c <= x or a >= x + 12 or e <= y or b >= y + 12)
        for annotation in annotations:
            self.assertEqual(annotation["A"]["S"], "URI")
            self.assertEqual(annotation["A"]["URI"], "https://example.com/caf%C3%A9")

        TestCase.write(what=d, where_to="test_chunk_with_url_wrapped_with_emoji.pdf")
        reopened = TestCase.read("test_chunk_with_url_wrapped_with_emoji.pdf")
        assert reopened is not None
        for annotation in reopened.get_page(0)["Annots"]:
            self.assertEqual(annotation["A"]["URI"], "https://example.com/caf%C3%A9")

    def test_chunk_with_url_empty(self) -> None:
        p = Page()
        Document().append_page(p)
        ChunkWithURL("", "https://example.com/").paint(
            available_space=(50, 50, 200, 200), page=p
        )
        self.assertEqual(len(p.get("Annots", [])), 0)

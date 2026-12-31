import io
import re

from PIL import Image as PILImage

from borb.pdf.document import Document
from borb.pdf.layout_element.image.emoji import Emoji
from borb.pdf.layout_element.image.image import Image
from borb.pdf.layout_element.text.chunk import Chunk
from borb.pdf.layout_element.text.heterogeneous_paragraph import HeterogeneousParagraph
from borb.pdf.page import Page
from borb.pdf.page_layout.single_column_layout import SingleColumnLayout
from tests.test_case import TestCase


class TestHeterogeneousParagraphEmoji(TestCase):

    def test_emoji_scales_to_its_surrounding_text(self) -> None:
        emoji = Emoji.BORB
        original_size = emoji.get_size((100, 100))
        original_box = emoji.get_previous_paint_box()

        small = Chunk("Small", font_size=10)
        large = Chunk("Large", font_size=24)
        small_width = small.get_size((400, 100))[0]
        large_width = large.get_size((400, 100))[0]
        paragraph = HeterogeneousParagraph(
            chunks=[emoji, small, emoji, large, emoji],
            multiplied_leading=1.0,
        )
        self.assertEqual(
            paragraph.get_size((400, 100)),
            (10 + small_width + 10 + large_width + 24, 24),
        )

        page = Page()
        document = Document().append_page(page)
        paragraph.paint(available_space=(50, 50, 400, 100), page=page)
        contents = page["Contents"]["DecodedBytes"]

        # The 10- and 24-point images sit on the same baseline as their text.
        self.assertIn(b"10 0 0 10 50 126 cm", contents)
        self.assertIn(f"10 0 0 10 {60 + small_width} 126 cm".encode(), contents)
        self.assertIn(
            f"24 0 0 24 {70 + small_width + large_width} 126 cm".encode(), contents
        )
        self.assertEqual(small.get_previous_paint_box(), (60, 126, small_width, 10))
        self.assertEqual(
            large.get_previous_paint_box(), (70 + small_width, 126, large_width, 24)
        )

        # A built-in Emoji is a shared Image instance and must remain unscaled.
        self.assertEqual(emoji.get_size((100, 100)), original_size)
        self.assertEqual(emoji.get_previous_paint_box(), original_box)

        TestCase.write(what=document, where_to="test_heterogeneous_paragraph_emoji.pdf")

    def test_inline_emoji_wraps_with_text(self) -> None:
        text = Chunk("A", font_size=20)
        text_width = text.get_size((100, 100))[0]
        paragraph = HeterogeneousParagraph(
            chunks=[text, Emoji.BORB, Emoji.BORB, Chunk("B", font_size=20)],
            multiplied_leading=1.0,
        )
        available_width = text_width + 20
        self.assertEqual(paragraph.get_size((available_width, 100))[1], 40)

        page = Page()
        Document().append_page(page)
        paragraph.paint(available_space=(0, 0, available_width, 100), page=page)
        contents = page["Contents"]["DecodedBytes"]
        self.assertIn(f"20 0 0 20 {text_width} 80 cm".encode(), contents)
        self.assertIn(b"20 0 0 20 0 60 cm", contents)

    def test_image_only_paragraph_uses_default_font_size(self) -> None:
        paragraph = HeterogeneousParagraph(
            chunks=[Emoji.BORB, Emoji.BORB], multiplied_leading=1.0
        )
        self.assertEqual(paragraph.get_size((100, 100)), (24, 12))

    def test_non_square_inline_image_preserves_aspect_ratio(self) -> None:
        buffer = io.BytesIO()
        PILImage.new("RGB", (40, 20)).save(buffer, format="PNG")
        image = Image(buffer.getvalue())
        paragraph = HeterogeneousParagraph(
            chunks=[Chunk("A", font_size=16), image],
            multiplied_leading=1.0,
        )
        self.assertEqual(
            paragraph.get_size((100, 100)),
            (Chunk("A", font_size=16).get_size((100, 100))[0] + 32, 16),
        )
        self.assertEqual(image.get_size((100, 100)), (40, 20))

    def test_spaces_around_emoji_are_respected(self) -> None:
        left = Chunk("Hello ")
        right = Chunk(" world")
        for preserve in (False, True):
            paragraph = HeterogeneousParagraph(
                chunks=[left, Emoji.BORB, right],
                multiplied_leading=1.0,
                preserve_whitespaces=preserve,
            )
            # With whitespace preservation, each space is measured as its own chunk.
            chunks = (
                [Chunk("Hello"), Chunk(" "), Chunk(" "), Chunk("world")]
                if preserve
                else [left, right]
            )
            self.assertEqual(
                paragraph.get_size((200, 100)),
                (sum(ch.get_size((200, 100))[0] for ch in chunks) + 12, 12),
            )

    def test_emoji_in_single_column_layout(self) -> None:
        page = Page(width_in_points=300, height_in_points=300)
        document = Document().append_page(page)
        layout = SingleColumnLayout(page, margin_left=40, margin_right=40)

        heading = HeterogeneousParagraph(
            chunks=[
                Emoji.ROCKET,
                Chunk(" Release ready ", font_size=20),
                Emoji.BORB_STICKER,
            ],
        )
        body = HeterogeneousParagraph(
            chunks=[
                Chunk("borb ", font_size=12),
                Emoji.BORB,
                Chunk(" can now render colorful emojis ", font_size=12),
                Emoji.ROCKET,
                Chunk(" alongside text, even across multiple lines.", font_size=12),
            ],
        )
        layout.append_layout_element(heading)
        layout.append_layout_element(body)

        heading_box = heading.get_previous_paint_box()
        body_box = body.get_previous_paint_box()
        assert heading_box is not None
        assert body_box is not None
        self.assertGreater(body_box[3], 12)
        self.assertLess(body_box[1] + body_box[3], heading_box[1])
        self.assertEqual(document.get_number_of_pages(), 1)
        contents = page["Contents"]["DecodedBytes"]
        self.assertEqual(
            len(re.findall(rb"20 0 0 20 [-0-9.]+ [-0-9.]+ cm", contents)), 2
        )
        self.assertEqual(
            len(re.findall(rb"12 0 0 12 [-0-9.]+ [-0-9.]+ cm", contents)), 2
        )
        TestCase.write(
            what=document, where_to="test_heterogeneous_paragraph_emoji_in_layout.pdf"
        )

import re

from borb.pdf import (
    Chunk,
    Document,
    HeterogeneousParagraph,
    Page,
    Paragraph,
    UnorderedList,
)
from tests.test_case import TestCase


class TestUnorderedListBulletAlignment(TestCase):

    def test_unordered_list_bullet_alignment(self) -> None:
        document = Document()
        page = Page(width_in_points=320, height_in_points=430)
        document.append_page(page)

        unordered = UnorderedList()
        unordered.append_layout_element(
            Paragraph(
                "Agenda and open actions",
                font_size=13,
                padding_top=5,
                padding_bottom=5,
            )
        )
        unordered.append_layout_element(
            Paragraph(
                "This deliberately long paragraph wraps onto several lines. "
                "The bullet belongs beside its first line only.",
                font_size=16,
                fixed_leading=3,
                multiplied_leading=1.5,
                padding_top=12,
                padding_bottom=8,
            )
        )
        unordered.append_layout_element(
            HeterogeneousParagraph(
                chunks=[Chunk("Mixed ", font_size=14), Chunk("sizes", font_size=20)],
                padding_top=9,
                padding_bottom=5,
            )
        )
        unordered.append_layout_element(
            Chunk("Padded chunk", font_size=10, padding_top=7, padding_bottom=3)
        )
        unordered.append_layout_element(
            UnorderedList(padding_top=6)
            .append_layout_element(
                Paragraph("Nested item", padding_top=4, fixed_leading=3)
            )
            .append_layout_element(Chunk("Another nested item"))
        )
        unordered.paint((20, 20, 280, 390), page)

        # Inspect the actual text matrices: each marker is smaller than the
        # corresponding text and centered just above its first baseline.
        matrices = re.findall(
            rb"/(F\d+) 1 Tf\n(\d+) 0 0 \d+ \d+ (\d+) Tm\n",
            page["Contents"]["DecodedBytes"],
        )
        fonts = page["Resources"]["Font"]
        markers = [
            i
            for i, (font, _, _) in enumerate(matrices)
            if fonts[font.decode()]["BaseFont"] == "ZapfDingbats"
        ]
        self.assertEqual(len(markers), 7)
        for marker in markers:
            _, size, y = matrices[marker]
            if marker + 1 in markers:
                # The nested list is painted bottom to top. Its parent marker
                # must instead align with the uppermost child marker.
                self.assertEqual(int(y), max(int(matrices[j][2]) for j in markers[1:3]))
                continue
            next_text = next(
                j for j in range(marker + 1, len(matrices)) if j not in markers
            )
            _, text_size, text_y = matrices[next_text]
            self.assertLess(int(size), int(text_size))
            self.assertEqual(int(y), int(text_y) + round(int(size) / 8))

        TestCase.write(
            what=document, where_to="test_unordered_list_bullet_alignment.pdf"
        )

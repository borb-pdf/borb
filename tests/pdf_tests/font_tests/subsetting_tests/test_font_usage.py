import pathlib

from borb.pdf import Document, Page, Paragraph, SingleColumnLayout, TrueTypeFont
from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts
from borb.pdf.font.subsetting.font_usage import FontUsage
from tests.test_case import TestCase


class TestFontUsage(TestCase):

    def test_font_usage_with_standard_font(self) -> None:
        """Collect unique characters from a standard font's text operands."""
        font = Standard14Fonts.get("Helvetica")
        document = Document()
        page = Page()
        document.append_page(page)
        SingleColumnLayout(page=page).append_layout_element(
            Paragraph(font=font, text="AVVA")
        )

        self.assertEqual(
            FontUsage.get_chars_by_font_id(page=page), {id(font): ["A", "V"]}
        )
        self.assertEqual(
            FontUsage.get_glyph_ids_by_font_id(page=page), {id(font): None}
        )

    def test_font_usage_with_embedded_true_type(self) -> None:
        """Collect unique characters from an embedded font's hex operands."""
        font_path = pathlib.Path(__file__).with_name("BitcountGridDouble-Regular.ttf")
        font = TrueTypeFont.from_file(where_from=font_path)

        document = Document()
        page = Page()
        document.append_page(page)
        SingleColumnLayout(page=page).append_layout_element(
            Paragraph(font=font, text="AVVA")
        )

        content = bytes(page["Contents"]["DecodedBytes"])
        self.assertIn(b"<0003>", content)  # A in this fixture
        self.assertIn(b"<0066>", content)  # V in this fixture

        usage = FontUsage.get_chars_by_font_id(page=page)
        self.assertEqual(usage, {id(font): ["A", "V"]})
        self.assertEqual(
            FontUsage.get_glyph_ids_by_font_id(page=page), {id(font): [3, 102]}
        )

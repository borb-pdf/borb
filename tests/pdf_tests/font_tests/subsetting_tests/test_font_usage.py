import pathlib

from fontTools import subset  # type: ignore[import-not-found,import-untyped]

from borb.pdf import (
    Document,
    Page,
    Font,
    TrueTypeFont,
    SingleColumnLayout,
    PageLayout,
    Paragraph,
)
from borb.pdf.font.subsetting.font_usage import FontUsage
from borb.pdf.primitives import name, stream
from tests.test_case import TestCase


class TestFontUsage(TestCase):

    def test_font_usage(self):

        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Paragraph(
            "Lorem ipsum dolor sit amet, consectetur adipiscing elit, "
            "sed do eiusmod tempor incididunt ut labore et dolore magna aliqua."
            "Ut enim"
            "ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat. "
            "Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur. "
            "Excepteur sint occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum.",
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to="test_paragraph.pdf")

        for font_id, chars in FontUsage.get_chars_by_font_id(d.get_page(0)).items():
            print(f"{font_id}: {''.join(chars)}")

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

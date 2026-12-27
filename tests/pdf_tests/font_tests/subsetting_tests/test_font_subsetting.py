import pathlib
import unittest

from borb.pdf import TrueTypeFont, Document, SingleColumnLayout, Paragraph, Page
from tests.test_case import TestCase


class TestFontSubsetting(TestCase):

    def test_subset_truetype_font(self) -> None:
        font_path = pathlib.Path(__file__).with_name("BitcountGridDouble-Regular.ttf")

        # Document WITH subsetting
        doc_01 = Document()
        page = Page()
        doc_01.append_page(page)
        SingleColumnLayout(page=page).append_layout_element(
            Paragraph(
                font=TrueTypeFont.from_file(where_from=font_path), text="Hello World!"
            )
        )
        self.write(
            what=doc_01,
            where_to="test_subset_truetype_font_WITH_subsetting.pdf",
            subset_fonts=True,
        )

        # Document WITHOUT subsetting
        doc_02 = Document()
        page = Page()
        doc_02.append_page(page)
        SingleColumnLayout(page=page).append_layout_element(
            Paragraph(
                font=TrueTypeFont.from_file(where_from=font_path), text="Hello World!"
            )
        )
        self.write(
            what=doc_02,
            where_to="test_subset_truetype_font_WITHOUT_subsetting.pdf",
            subset_fonts=False,
        )

        # check size
        assets = self.get_assets_dir()
        self.assertLess(
            (assets / "test_subset_truetype_font_WITH_subsetting.pdf").stat().st_size,
            (assets / "test_subset_truetype_font_WITHOUT_subsetting.pdf")
            .stat()
            .st_size,
        )

    def test_subset_standard_11_font(self) -> None:
        # Document WITH subsetting
        doc_01 = Document()
        page = Page()
        doc_01.append_page(page)
        SingleColumnLayout(page=page).append_layout_element(
            Paragraph(text="Hello World!")
        )
        self.write(
            what=doc_01,
            where_to="test_subset_standard_11_font_WITH_subsetting.pdf",
            subset_fonts=True,
        )

        # Document WITHOUT subsetting
        doc_02 = Document()
        page = Page()
        doc_02.append_page(page)
        SingleColumnLayout(page=page).append_layout_element(
            Paragraph(text="Hello World!")
        )
        self.write(
            what=doc_02,
            where_to="test_subset_standard_11_font_WITHOUT_subsetting.pdf",
            subset_fonts=False,
        )

        # check size
        assets = self.get_assets_dir()
        self.assertEqual(
            (assets / "test_subset_standard_11_font_WITH_subsetting.pdf")
            .stat()
            .st_size,
            (assets / "test_subset_standard_11_font_WITHOUT_subsetting.pdf")
            .stat()
            .st_size,
        )

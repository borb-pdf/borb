import os
import random
import unittest

from borb.pdf import (
    Document,
    Page,
    SingleColumnLayout,
    Paragraph,
    Lipsum,
    PageLayout,
    GoogleTrueTypeFont,
    X11Color,
    Image,
)
from borb.pdf.conformance import Conformance
from tests.test_case import TestCase


class TestConformance(TestCase):

    #
    # PRIVATE
    #

    @staticmethod
    def __build_pdf_document(conformance: Conformance, output_path: str) -> None:
        d: Document = Document(
            conformance=conformance, on_non_conformance_print_warning=True
        )

        p: Page = Page()
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)

        # google font api
        TestConformance.__require_google_fonts_api_key()

        # title
        random.seed(0)
        l.append_layout_element(
            Paragraph(
                Lipsum.generate_lorem_ipsum(64),
                font_size=20,
                font_color=X11Color.YELLOW_MUNSELL,
                font=GoogleTrueTypeFont.from_google_font_api(name="Acme"),
            )
        )

        # body
        l.append_layout_element(
            Paragraph(
                Lipsum.generate_lorem_ipsum(300),
                font_size=12,
                font=GoogleTrueTypeFont.from_google_font_api(name="Acme"),
            )
        )

        # image
        l.append_layout_element(
            Image(
                bytes_path_pil_image_or_url="https://images.unsplash.com/photo-1501438400798-b40ff50396c8",
                size=(200, 200),
            )
        )

        # output
        TestCase.write(what=d, where_to=output_path)

    @staticmethod
    def __require_google_fonts_api_key() -> None:
        """Use the environment or local test setup, skipping when no key is set."""
        if os.environ.get("GOOGLE_FONTS_API_KEY"):
            return
        try:
            from tests.secrets import populate_os_environ  # type: ignore[import-not-found]
        except ModuleNotFoundError as error:
            if error.name != "tests.secrets":
                raise
        else:
            populate_os_environ()

        if not os.environ.get("GOOGLE_FONTS_API_KEY"):
            raise unittest.SkipTest("Set GOOGLE_FONTS_API_KEY to run this test.")

    #
    # PUBLIC
    #

    def test_pdf_a_1_a(self) -> None:
        TestConformance.__build_pdf_document(
            conformance=Conformance.PDF_A_1A, output_path="test_pdf_a_1_a.pdf"
        )

    def test_pdf_a_1_b(self) -> None:
        TestConformance.__build_pdf_document(
            conformance=Conformance.PDF_A_1B, output_path="test_pdf_a_1_b.pdf"
        )

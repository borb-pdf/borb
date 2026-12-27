from borb.pdf.color.x11_color import X11Color
from borb.pdf.document import Document
from borb.pdf.layout_element.image.watermark import Watermark
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestWatermarkBackground(TestCase):

    def test_watermark_background(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        Watermark(text="borb 2024", background_color=X11Color.YELLOW_MUNSELL).paint(
            available_space=(0, 0, 100, 100), page=p
        )

        TestCase.write(what=d, where_to="test_watermark_background.pdf")

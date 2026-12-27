import unittest

from borb.pdf.color.x11_color import X11Color
from borb.pdf.document import Document
from borb.pdf.layout_element.image.openai_image import OpenAIImage
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestOpenAIImageBackground(TestCase):

    @unittest.skipIf(True, "Takes credits to execute")
    def test_openai_image_background(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        try:
            from tests.secrets import populate_os_environ  # type: ignore[import-not-found,import-untyped]

            populate_os_environ()
        except:
            pass
        OpenAIImage(
            prompt="A rotund yellow bird, enjoying life",
            background_color=X11Color.YELLOW_MUNSELL,
            padding_top=10,
            padding_left=10,
            padding_right=10,
            padding_bottom=10,
            size=(80, 80),
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to="test_openai_image_background.pdf")

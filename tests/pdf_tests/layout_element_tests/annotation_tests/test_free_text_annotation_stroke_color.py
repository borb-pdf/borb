import random

from borb.pdf.color.x11_color import X11Color
from borb.pdf.document import Document
from borb.pdf.layout_element.annotation.free_text_annotation import FreeTextAnnotation
from borb.pdf.lipsum.lipsum import Lipsum
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestFreeTextAnnotationStrokeColor(TestCase):

    def test_free_text_annotation_stroke_color(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        random.seed(0)
        FreeTextAnnotation(
            contents=Lipsum.generate_lorem_ipsum(50),
            stroke_color=X11Color.YELLOW_MUNSELL,
            size=(100, 100),
        ).paint(
            available_space=(
                x,
                y,
                w,
                h,
            ),
            page=p,
        )

        TestCase.write(what=d, where_to="test_free_text_annotation_stroke_color.pdf")

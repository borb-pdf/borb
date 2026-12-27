import random

from borb.pdf.color.x11_color import X11Color
from borb.pdf.document import Document
from borb.pdf.layout_element.annotation.ink_annotation import InkAnnotation
from borb.pdf.layout_element.shape.line_art import LineArt
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestInkAnnotationBackground(TestCase):

    def test_ink_annotation_background(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        random.seed(0)
        InkAnnotation(
            background_color=X11Color.YELLOW_MUNSELL,
            shape=LineArt.blob(),
            size=(100, 100),
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to="test_ink_annotation_background.pdf")

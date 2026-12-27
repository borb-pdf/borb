from borb.pdf.document import Document
from borb.pdf.layout_element.image.equation import Equation
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestEquationFontSize(TestCase):

    def test_equation_font_size_small(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Equation(
            latex_syntax=r"x = \frac {-b \pm \sqrt{b^2 -4ac}} {2a}", font_size=8
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to="test_equation_font_size_small.pdf")

    def test_equation_font_size_medium(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Equation(
            latex_syntax=r"x = \frac {-b \pm \sqrt{b^2 -4ac}} {2a}", font_size=12
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to="test_equation_font_size_medium.pdf")

    def test_equation_font_size_large(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Equation(
            latex_syntax=r"x = \frac {-b \pm \sqrt{b^2 -4ac}} {2a}", font_size=16
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to="test_equation_font_size_large.pdf")

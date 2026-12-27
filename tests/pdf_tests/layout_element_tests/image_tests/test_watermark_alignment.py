from borb.pdf.document import Document
from borb.pdf.layout_element.image.watermark import Watermark
from borb.pdf.layout_element.layout_element import LayoutElement
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestWatermarkAlignment(TestCase):

    def test_watermark_left_top(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        Watermark(
            text="borb 2024",
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(available_space=(0, 0, 100, 100), page=p)

        TestCase.write(what=d, where_to="test_watermark_left_top.pdf")

    def test_watermark_left_middle(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        Watermark(
            text="borb 2024",
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(available_space=(0, 0, 100, 100), page=p)

        TestCase.write(what=d, where_to="test_watermark_left_middle.pdf")

    def test_watermark_left_bottom(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        Watermark(
            text="borb 2024",
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(available_space=(0, 0, 100, 100), page=p)

        TestCase.write(what=d, where_to="test_watermark_left_bottom.pdf")

    def test_watermark_middle_top(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        Watermark(
            text="borb 2024",
            horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(available_space=(0, 0, 100, 100), page=p)

        TestCase.write(what=d, where_to="test_watermark_middle_top.pdf")

    def test_watermark_middle_middle(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        Watermark(
            text="borb 2024",
            horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(available_space=(0, 0, 100, 100), page=p)

        TestCase.write(what=d, where_to="test_watermark_middle_middle.pdf")

    def test_watermark_middle_bottom(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        Watermark(
            text="borb 2024",
            horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(available_space=(0, 0, 100, 100), page=p)

        TestCase.write(what=d, where_to="test_watermark_middle_bottom.pdf")

    def test_watermark_right_top(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        Watermark(
            text="borb 2024",
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(available_space=(0, 0, 100, 100), page=p)

        TestCase.write(what=d, where_to="test_watermark_right_top.pdf")

    def test_watermark_right_middle(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        Watermark(
            text="borb 2024",
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(available_space=(0, 0, 100, 100), page=p)

        TestCase.write(what=d, where_to="test_watermark_right_middle.pdf")

    def test_watermark_right_bottom(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        Watermark(
            text="borb 2024",
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(available_space=(0, 0, 100, 100), page=p)

        TestCase.write(what=d, where_to="test_watermark_right_bottom.pdf")

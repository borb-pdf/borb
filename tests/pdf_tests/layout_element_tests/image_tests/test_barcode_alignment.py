from borb.pdf.document import Document
from borb.pdf.layout_element.image.barcode import Barcode
from borb.pdf.layout_element.layout_element import LayoutElement
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestBarcodeAlignment(TestCase):

    def test_barcode_alignment_left_top(self) -> None:

        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Barcode(
            barcode_data="0123456789",
            barcode_type=Barcode.BarcodeType.CODE_39,
            size=(100, 100),
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to=f"test_barcode_alignment_left_top.pdf")

    def test_barcode_alignment_left_middle(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Barcode(
            barcode_data="0123456789",
            barcode_type=Barcode.BarcodeType.CODE_39,
            size=(100, 100),
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to=f"test_barcode_alignment_left_middle.pdf")

    def test_barcode_alignment_left_bottom(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Barcode(
            barcode_data="0123456789",
            barcode_type=Barcode.BarcodeType.CODE_39,
            size=(100, 100),
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(where_to=f"test_barcode_alignment_left_bottom.pdf", what=d)

    def test_barcode_alignment_middle_top(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Barcode(
            barcode_data="0123456789",
            barcode_type=Barcode.BarcodeType.CODE_39,
            size=(100, 100),
            horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(where_to=f"test_barcode_alignment_middle_top.pdf", what=d)

    def test_barcode_alignment_middle_middle(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Barcode(
            barcode_data="0123456789",
            barcode_type=Barcode.BarcodeType.CODE_39,
            size=(100, 100),
            horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(where_to=f"test_barcode_alignment_middle_middle.pdf", what=d)

    def test_barcode_alignment_middle_bottom(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Barcode(
            barcode_data="0123456789",
            barcode_type=Barcode.BarcodeType.CODE_39,
            size=(100, 100),
            horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to=f"test_barcode_alignment_middle_bottom.pdf")

    def test_barcode_alignment_right_top(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Barcode(
            barcode_data="0123456789",
            barcode_type=Barcode.BarcodeType.CODE_39,
            size=(100, 100),
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to=f"test_barcode_alignment_right_top.pdf")

    def test_barcode_alignment_right_middle(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Barcode(
            barcode_data="0123456789",
            barcode_type=Barcode.BarcodeType.CODE_39,
            size=(100, 100),
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to=f"test_barcode_alignment_right_middle.pdf")

    def test_barcode_alignment_right_bottom(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Barcode(
            barcode_data="0123456789",
            barcode_type=Barcode.BarcodeType.CODE_39,
            size=(100, 100),
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to=f"test_barcode_alignment_right_bottom.pdf")

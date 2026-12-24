from borb.pdf.document import Document
from borb.pdf.layout_element.form.radio_button import RadioButton
from borb.pdf.layout_element.layout_element import LayoutElement
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestRadioButtonAlignment(TestCase):

    def test_radio_button_left_top(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        RadioButton(
            field_name="radio_field",
            option_value="Yes",
            value=True,
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        widget_x: int = x
        widget_y: int = y + h - 12
        self.assertEqual(
            p["Annots"][0]["Rect"], [widget_x, widget_y, widget_x + 12, widget_y + 12]
        )

        TestCase.write(what=d, where_to="test_radio_button_left_top.pdf")

    def test_radio_button_left_middle(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        RadioButton(
            field_name="radio_field",
            option_value="Yes",
            value=True,
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        widget_x: int = x
        widget_y: int = y + (h - 12) // 2
        self.assertEqual(
            p["Annots"][0]["Rect"], [widget_x, widget_y, widget_x + 12, widget_y + 12]
        )

        TestCase.write(what=d, where_to="test_radio_button_left_middle.pdf")

    def test_radio_button_left_bottom(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        RadioButton(
            field_name="radio_field",
            option_value="Yes",
            value=True,
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        widget_x: int = x
        widget_y: int = y
        self.assertEqual(
            p["Annots"][0]["Rect"], [widget_x, widget_y, widget_x + 12, widget_y + 12]
        )

        TestCase.write(what=d, where_to="test_radio_button_left_bottom.pdf")

    def test_radio_button_middle_top(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        RadioButton(
            field_name="radio_field",
            option_value="Yes",
            value=True,
            horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        widget_x: int = x + (w - 12) // 2
        widget_y: int = y + h - 12
        self.assertEqual(
            p["Annots"][0]["Rect"], [widget_x, widget_y, widget_x + 12, widget_y + 12]
        )

        TestCase.write(what=d, where_to="test_radio_button_middle_top.pdf")

    def test_radio_button_middle_middle(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        RadioButton(
            field_name="radio_field",
            option_value="Yes",
            value=True,
            horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        widget_x: int = x + (w - 12) // 2
        widget_y: int = y + (h - 12) // 2
        self.assertEqual(
            p["Annots"][0]["Rect"], [widget_x, widget_y, widget_x + 12, widget_y + 12]
        )

        TestCase.write(what=d, where_to="test_radio_button_middle_middle.pdf")

    def test_radio_button_middle_bottom(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        RadioButton(
            field_name="radio_field",
            option_value="Yes",
            value=True,
            horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        widget_x: int = x + (w - 12) // 2
        widget_y: int = y
        self.assertEqual(
            p["Annots"][0]["Rect"], [widget_x, widget_y, widget_x + 12, widget_y + 12]
        )

        TestCase.write(what=d, where_to="test_radio_button_middle_bottom.pdf")

    def test_radio_button_right_top(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        RadioButton(
            field_name="radio_field",
            option_value="Yes",
            value=True,
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        widget_x: int = x + w - 12
        widget_y: int = y + h - 12
        self.assertEqual(
            p["Annots"][0]["Rect"], [widget_x, widget_y, widget_x + 12, widget_y + 12]
        )

        TestCase.write(what=d, where_to="test_radio_button_right_top.pdf")

    def test_radio_button_right_middle(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        RadioButton(
            field_name="radio_field",
            option_value="Yes",
            value=True,
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(
            available_space=(
                x,
                y,
                w,
                h,
            ),
            page=p,
        )

        widget_x: int = x + w - 12
        widget_y: int = y + (h - 12) // 2
        self.assertEqual(
            p["Annots"][0]["Rect"], [widget_x, widget_y, widget_x + 12, widget_y + 12]
        )

        TestCase.write(what=d, where_to="test_radio_button_right_middle.pdf")

    def test_radio_button_right_bottom(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        RadioButton(
            field_name="radio_field",
            option_value="Yes",
            value=True,
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        widget_x: int = x + w - 12
        widget_y: int = y
        self.assertEqual(
            p["Annots"][0]["Rect"], [widget_x, widget_y, widget_x + 12, widget_y + 12]
        )

        TestCase.write(what=d, where_to="test_radio_button_right_bottom.pdf")

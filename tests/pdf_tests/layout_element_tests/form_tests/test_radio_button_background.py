from borb.pdf import RadioButton, X11Color
from borb.pdf.document import Document
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestRadioButtonBackground(TestCase):

    def test_radio_button_background(self) -> None:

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
            background_color=X11Color.YELLOW_MUNSELL,
        ).paint(available_space=(x, y, w, h), page=p)

        widget_x: int = x
        widget_y: int = y + h - 12
        self.assertEqual(
            p["Annots"][0]["Rect"], [widget_x, widget_y, widget_x + 12, widget_y + 12]
        )

        TestCase.write(what=d, where_to="test_radio_button_background.pdf")

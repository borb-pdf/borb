from borb.pdf import (
    CheckBox,
    RadioButton,
    SingleColumnLayout,
    FlexibleColumnWidthTable,
    Paragraph,
)
from borb.pdf.document import Document
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestRadioButton(TestCase):

    def test_radio_button(self) -> None:

        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # layout
        layout: SingleColumnLayout = SingleColumnLayout(page=p)

        # table
        layout.append_layout_element(
            FlexibleColumnWidthTable(number_of_columns=2, number_of_rows=2)
            .append_layout_element(
                RadioButton(
                    field_name="radio_field_1",
                    option_value="Yes",
                    value=True,
                    padding_right=4,
                )
            )
            .append_layout_element(Paragraph("Yes"))
            .append_layout_element(
                RadioButton(
                    field_name="radio_field_1", option_value="No", padding_right=4
                )
            )
            .append_layout_element(Paragraph("No"))
            .no_borders()
        )

        TestCase.write(what=d, where_to="test_radio_button.pdf")

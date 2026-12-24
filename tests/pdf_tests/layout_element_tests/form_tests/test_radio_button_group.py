import pathlib
import tempfile

from borb.pdf import Document, Page, PDF, RadioButton
from tests.test_case import TestCase


class TestRadioButtonGroup(TestCase):

    def test_radio_button_group(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)

        RadioButton(field_name="choice", option_value="Yes", value=True).paint(
            available_space=(50, 700, 100, 30), page=p
        )
        RadioButton(field_name="choice", option_value="No", default_value=True).paint(
            available_space=(50, 650, 100, 30), page=p
        )
        RadioButton(field_name="other", option_value="Yes", value=True).paint(
            available_space=(50, 600, 100, 30), page=p
        )

        # verify the group, the individual widget states and its reset value
        fields = d["Trailer"]["Root"]["AcroForm"]["Fields"]
        self.assertEqual(len(fields), 2)
        group = fields[0]
        self.assertEqual(group["FT"], "Btn")
        self.assertEqual(group["T"], "choice")
        self.assertEqual(group["Ff"], (1 << 15) | (1 << 14))
        self.assertEqual(group["V"], "Yes")
        self.assertEqual(group["DV"], "No")
        self.assertEqual(len(group["Kids"]), 2)
        self.assertEqual([x["AS"] for x in group["Kids"]], ["Yes", "Off"])
        self.assertEqual(set(group["Kids"][0]["AP"]["N"]), {"Off", "Yes"})
        self.assertEqual(set(group["Kids"][1]["AP"]["N"]), {"Off", "No"})
        self.assertEqual(fields[1]["V"], "Yes")
        self.assertIs(group["Kids"][0], p["Annots"][0])
        self.assertIs(group["Kids"][1]["Parent"], group)

        # verify that the group survives serialization
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "radio_button_group.pdf"
            PDF.write(what=d, where_to=path)
            result = PDF.read(where_from=path)
            assert result is not None
            read_fields = result["Trailer"]["Root"]["AcroForm"]["Fields"]
            self.assertEqual(len(read_fields), 2)
            self.assertEqual(read_fields[0]["V"], "Yes")
            self.assertEqual(read_fields[0]["DV"], "No")
            self.assertEqual(len(read_fields[0]["Kids"]), 2)
            self.assertEqual([x["AS"] for x in read_fields[0]["Kids"]], ["Yes", "Off"])

    def test_radio_button_group_duplicate_option(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        RadioButton(field_name="choice", option_value="Yes").paint(
            available_space=(50, 700, 100, 30), page=p
        )
        with self.assertRaisesRegex(ValueError, "Duplicate radio option"):
            RadioButton(field_name="choice", option_value="Yes").paint(
                available_space=(50, 650, 100, 30), page=p
            )

    def test_radio_button_group_multiple_selections(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        RadioButton(field_name="choice", option_value="Yes", value=True).paint(
            available_space=(50, 700, 100, 30), page=p
        )
        with self.assertRaisesRegex(ValueError, "only one initial selection"):
            RadioButton(field_name="choice", option_value="No", value=True).paint(
                available_space=(50, 650, 100, 30), page=p
            )

    def test_radio_button_group_multiple_defaults(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        RadioButton(field_name="choice", option_value="Yes", default_value=True).paint(
            available_space=(50, 700, 100, 30), page=p
        )
        with self.assertRaisesRegex(ValueError, "only one reset selection"):
            RadioButton(
                field_name="choice", option_value="No", default_value=True
            ).paint(available_space=(50, 650, 100, 30), page=p)

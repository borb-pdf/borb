from borb.pdf import CheckBox, Chunk, TextBox
from borb.pdf.document import Document
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestCheckBox(TestCase):

    def test_check_box(self) -> None:

        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        CheckBox().paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_check_box.pdf")

    def test_check_box_multiple_values(self) -> None:
        d: Document = Document()
        p: Page = Page(width_in_points=300, height_in_points=260)
        d.append_page(p)

        # Place another field before the checkboxes to test an existing /Annots list.
        TextBox(field_name="name").paint(available_space=(30, 210, 220, 24), page=p)
        cases = [
            ("checked", True, False),
            ("default_only", False, True),
            ("both", True, True),
            ("neither", False, False),
        ]
        for i, (field_name, value, default_value) in enumerate(cases):
            y = 172 - i * 36
            CheckBox(
                field_name=field_name,
                value=value,
                default_value=default_value,
                font_size=16,
            ).paint(available_space=(30, y, 16, 16), page=p)
            Chunk(field_name).paint(available_space=(60, y, 200, 16), page=p)

        fields = d["Trailer"]["Root"]["AcroForm"]["Fields"]
        self.assertEqual(len(fields), 5)
        self.assertEqual(len(p["Annots"]), 5)
        for i, (field_name, value, default_value) in enumerate(cases, 1):
            widget = p["Annots"][i]
            self.assertIs(widget, fields[i])
            self.assertEqual(widget["T"], field_name)
            self.assertEqual(widget["V"], "Yes" if value else "Off")
            self.assertEqual(widget["AS"], widget["V"])
            self.assertEqual(widget["DV"], "Yes" if default_value else "Off")

        # Check both the rendered appearance and the saved field dictionaries.
        TestCase.write(what=d, where_to="test_check_box_multiple_values.pdf")
        result = TestCase.read(where_from="test_check_box_multiple_values.pdf")
        assert result is not None
        read_fields = result["Trailer"]["Root"]["AcroForm"]["Fields"]
        read_annots = result.get_page(0)["Annots"]
        self.assertEqual(len(read_annots), 5)
        self.assertEqual(len(read_fields), 5)
        self.assertEqual(read_annots[0]["T"], "name")
        for i, (field_name, value, default_value) in enumerate(cases, 1):
            widget = read_annots[i]
            self.assertEqual(widget["T"], field_name)
            self.assertEqual(widget["AS"], "Yes" if value else "Off")
            self.assertEqual(read_fields[i]["V"], widget["AS"])
            self.assertEqual(read_fields[i]["DV"], "Yes" if default_value else "Off")
            appearances = widget["AP"]["N"]
            self.assertEqual(set(appearances), {"Off", "Yes"})
            self.assertEqual(appearances["Off"]["DecodedBytes"], b"/Tx BMC\nEMC\n")
            self.assertIn(b"[<34>] TJ", appearances["Yes"]["DecodedBytes"])

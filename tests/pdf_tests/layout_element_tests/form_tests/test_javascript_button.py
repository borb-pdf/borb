from borb.pdf import Button, JavascriptButton, TextBox
from borb.pdf.document import Document
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestJavascriptButton(TestCase):

    def test_javascript_button(self) -> None:

        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        JavascriptButton(
            text="Lorem",
            javascript="alert('Hello World!')",
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_javascript_button.pdf")

    def test_javascript_button_multiple_actions(self) -> None:
        d: Document = Document()
        p: Page = Page(width_in_points=300, height_in_points=230)
        d.append_page(p)

        # Verify that a JavaScript button can coexist with other form fields.
        TextBox(field_name="name").paint(available_space=(30, 180, 240, 24), page=p)
        first_script = "app.alert('Hello (borb)!');\n"
        second_script = r'app.alert("C:\\temp\\file");'
        JavascriptButton(
            text="Say hello",
            javascript=first_script,
        ).paint(available_space=(30, 125, 240, 24), page=p)
        JavascriptButton(
            text="Show path",
            javascript=second_script,
        ).paint(available_space=(30, 85, 240, 24), page=p)
        Button(text="Reset").paint(available_space=(30, 45, 240, 24), page=p)

        # Check action dispatch before serialization.
        fields = d["Trailer"]["Root"]["AcroForm"]["Fields"]
        self.assertEqual(len(fields), 4)
        self.assertEqual(fields[1]["AA"]["D"]["S"], "JavaScript")
        self.assertEqual(fields[2]["AA"]["D"]["S"], "JavaScript")
        self.assertEqual(fields[3]["AA"]["D"]["S"], "ResetForm")
        self.assertEqual(len(p["Annots"]), 4)
        self.assertEqual(len({field["T"] for field in fields}), 4)
        for field, annot in zip(fields, p["Annots"]):
            self.assertIs(field, annot)

        # Check that the generated file preserves every action and its code.
        TestCase.write(what=d, where_to="test_javascript_button_multiple_actions.pdf")
        result = TestCase.read(where_from="test_javascript_button_multiple_actions.pdf")
        assert result is not None
        read_fields = result["Trailer"]["Root"]["AcroForm"]["Fields"]
        read_annots = result.get_page(0)["Annots"]
        self.assertEqual(len(read_fields), 4)
        self.assertEqual(len(read_annots), 4)
        self.assertEqual(
            [field["T"] for field in read_fields],
            ["name", "field-001", "field-002", "field-003"],
        )
        for i, script in enumerate((first_script, second_script), 1):
            action = read_annots[i]["AA"]["D"]
            self.assertEqual(action["Type"], "Action")
            self.assertEqual(action["S"], "JavaScript")
            self.assertEqual(action["JS"], script)
            self.assertEqual(read_fields[i]["AA"]["D"], action)
        self.assertEqual(read_annots[3]["AA"]["D"]["S"], "ResetForm")
        self.assertNotIn("JS", read_annots[3]["AA"]["D"])

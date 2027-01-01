from borb.pdf import Document, HorizontalBreak, Page, SingleColumnLayout, X11Color
from tests.test_case import TestCase


class TestHorizontalBreak(TestCase):

    def test_horizontal_break(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)

        layout: SingleColumnLayout = SingleColumnLayout(p)
        layout.append_layout_element(HorizontalBreak(line_width=3, margin_bottom=20))
        layout.append_layout_element(
            HorizontalBreak(
                line_color=X11Color.RED,
                line_width=3,
                dash_pattern=[12, 4],
                dash_phase=3,
                margin_bottom=20,
            )
        )
        layout.append_layout_element(
            HorizontalBreak(
                line_color=X11Color.BLUE,
                line_width=3,
                dash_pattern=[8, 3, 2, 3],
            )
        )

        decoded_bytes: bytes = p["Contents"]["DecodedBytes"]
        self.assertIn(b"0.0 0.0 0.0 RG\n", decoded_bytes)
        self.assertIn(b"1.0 0.0 0.0 RG\n", decoded_bytes)
        self.assertIn(b"0.0 0.0 1.0 RG\n", decoded_bytes)
        self.assertIn(b"[] 0 d\n", decoded_bytes)
        self.assertIn(b"[12 4] 3 d\n", decoded_bytes)
        self.assertIn(b"[8 3 2 3] 0 d\n", decoded_bytes)
        self.assertEqual(decoded_bytes.count(b"S\n"), 3)
        self.assertEqual(d.get_number_of_pages(), 1)
        TestCase.write(what=d, where_to="test_horizontal_break.pdf")

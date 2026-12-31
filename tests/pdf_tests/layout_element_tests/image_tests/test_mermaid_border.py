import importlib.util
import unittest

from borb.pdf import Document, Mermaid, Page, X11Color
from tests.test_case import TestCase


@unittest.skipUnless(
    importlib.util.find_spec("mermaidx") is not None, "MermaidX is not installed"
)
class TestMermaidBorder(TestCase):

    def test_mermaid_border(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)

        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * x
        h: int = p.get_size()[1] - 2 * y

        Mermaid(
            mermaid_syntax="flowchart LR; A[Hello] --> B[World]",
            size=(180, 31),
            background_color=X11Color.LIGHT_GRAY,
            border_color=X11Color.DARK_GRAY,
            border_radius_top_left=10,
            border_radius_top_right=10,
            border_radius_bottom_left=10,
            border_width_top=1,
            border_width_right=2,
            border_width_bottom=3,
            border_width_left=4,
            border_dash_pattern=[5],
            padding_top=10,
            padding_left=10,
            padding_bottom=10,
            padding_right=10,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_border.pdf")

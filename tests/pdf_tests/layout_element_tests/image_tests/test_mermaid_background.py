import importlib.util
import unittest

from borb.pdf import Document, Mermaid, Page, X11Color
from tests.test_case import TestCase


@unittest.skipUnless(
    importlib.util.find_spec("mermaidx") is not None, "MermaidX is not installed"
)
class TestMermaidBackground(TestCase):

    def test_mermaid_background(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)

        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * x
        h: int = p.get_size()[1] - 2 * y

        Mermaid(
            mermaid_syntax="flowchart LR; A[Hello] --> B[World]",
            background_color=X11Color.YELLOW_MUNSELL,
            size=(180, 31),
            padding_bottom=10,
            padding_left=10,
            padding_right=10,
            padding_top=10,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_background.pdf")

import importlib.util
import unittest

from borb.pdf import Document, Mermaid, Page, SingleColumnLayout
from tests.test_case import TestCase


@unittest.skipUnless(
    importlib.util.find_spec("mermaidx") is not None, "MermaidX is not installed"
)
class TestMermaidMargin(TestCase):

    def test_mermaid_margin(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        layout = SingleColumnLayout(p)
        layout.append_layout_element(
            Mermaid(
                mermaid_syntax="flowchart LR; A[Hello] --> B[World]",
                size=(180, 31),
                margin_bottom=40,
            )
        )
        layout.append_layout_element(
            Mermaid(
                mermaid_syntax="flowchart LR; A[Hello] --> B[World]",
                size=(180, 31),
                margin_top=25,
            )
        )

        TestCase.write(what=d, where_to="test_mermaid_margin.pdf")

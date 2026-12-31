import importlib.util
import unittest

from borb.pdf import Document, Mermaid, Page
from tests.test_case import TestCase


@unittest.skipUnless(
    importlib.util.find_spec("mermaidx") is not None, "MermaidX is not installed"
)
class TestMermaid(TestCase):

    def test_mermaid_flowchart(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)

        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * x
        h: int = p.get_size()[1] - 2 * y

        Mermaid(
            mermaid_syntax="flowchart LR; A[Hello] --> B[World]",
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_flowchart.pdf")

    def test_mermaid_sequence_diagram(self) -> None:
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)

        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * x
        h: int = p.get_size()[1] - 2 * y

        Mermaid(
            mermaid_syntax="sequenceDiagram\nAlice->>Bob: Hello\nBob-->>Alice: Hello",
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_sequence_diagram.pdf")

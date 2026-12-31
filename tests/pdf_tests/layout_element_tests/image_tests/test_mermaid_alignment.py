import importlib.util
import unittest

from borb.pdf import Document, LayoutElement, Mermaid, Page
from tests.test_case import TestCase


@unittest.skipUnless(
    importlib.util.find_spec("mermaidx") is not None, "MermaidX is not installed"
)
class TestMermaidAlignment(TestCase):

    def test_mermaid_alignment_left_top(self) -> None:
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
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_alignment_left_top.pdf")

    def test_mermaid_alignment_left_middle(self) -> None:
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
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_alignment_left_middle.pdf")

    def test_mermaid_alignment_left_bottom(self) -> None:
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
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_alignment_left_bottom.pdf")

    def test_mermaid_alignment_middle_top(self) -> None:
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
            horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_alignment_middle_top.pdf")

    def test_mermaid_alignment_middle_middle(self) -> None:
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
            horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_alignment_middle_middle.pdf")

    def test_mermaid_alignment_middle_bottom(self) -> None:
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
            horizontal_alignment=LayoutElement.HorizontalAlignment.MIDDLE,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_alignment_middle_bottom.pdf")

    def test_mermaid_alignment_right_top(self) -> None:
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
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_alignment_right_top.pdf")

    def test_mermaid_alignment_right_middle(self) -> None:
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
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_alignment_right_middle.pdf")

    def test_mermaid_alignment_right_bottom(self) -> None:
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
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_alignment_right_bottom.pdf")

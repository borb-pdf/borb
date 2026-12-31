import importlib.util
import unittest

from borb.pdf import Document, LayoutElement, Mermaid, Page, X11Color
from tests.test_case import TestCase


@unittest.skipUnless(
    importlib.util.find_spec("mermaidx") is not None, "MermaidX is not installed"
)
class TestMermaidPadding(TestCase):

    def test_mermaid_padding_left(self) -> None:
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
            padding_left=40,
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_padding_left.pdf")

    def test_mermaid_padding_top(self) -> None:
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
            padding_top=40,
            horizontal_alignment=LayoutElement.HorizontalAlignment.LEFT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_padding_top.pdf")

    def test_mermaid_padding_right(self) -> None:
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
            padding_right=40,
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_padding_right.pdf")

    def test_mermaid_padding_bottom(self) -> None:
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
            padding_bottom=40,
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(available_space=(x, y, w, h), page=p)

        TestCase.write(what=d, where_to="test_mermaid_padding_bottom.pdf")

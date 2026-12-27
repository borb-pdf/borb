from borb.pdf import (
    Document,
    PageLayout,
    SingleColumnLayout,
    Page,
    Chunk,
    X11Color,
)
from tests.test_case import TestCase


class TestChunkCharacterSpacing(TestCase):

    def test_chunk_character_spacing_00(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            Chunk(
                "Lorem Ipsum",
                border_color=X11Color.RED,
                border_width_top=1,
                border_width_right=1,
                border_width_bottom=1,
                border_width_left=1,
                character_spacing=0,
            )
        )

        TestCase.write(what=d, where_to="test_chunk_character_spacing_00.pdf")

    def test_chunk_character_spacing_01(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            Chunk(
                "Lorem Ipsum",
                border_color=X11Color.RED,
                border_width_top=1,
                border_width_right=1,
                border_width_bottom=1,
                border_width_left=1,
                character_spacing=0.1,
            )
        )

    def test_chunk_character_spacing_02(self) -> None:

        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            Chunk(
                "Lorem Ipsum",
                border_color=X11Color.RED,
                border_width_top=1,
                border_width_right=1,
                border_width_bottom=1,
                border_width_left=1,
                character_spacing=0.2,
            )
        )

        TestCase.write(what=d, where_to="test_chunk_character_spacing_02.pdf")

    def test_chunk_character_spacing_03(self) -> None:

        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            Chunk(
                "Lorem Ipsum",
                border_color=X11Color.RED,
                border_width_top=1,
                border_width_right=1,
                border_width_bottom=1,
                border_width_left=1,
                character_spacing=0.3,
            )
        )

        TestCase.write(what=d, where_to="test_chunk_character_spacing_03.pdf")

    def test_chunk_character_spacing_04(self) -> None:

        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            Chunk(
                "Lorem Ipsum",
                border_color=X11Color.RED,
                border_width_top=1,
                border_width_right=1,
                border_width_bottom=1,
                border_width_left=1,
                character_spacing=0.4,
            )
        )

        TestCase.write(what=d, where_to="test_chunk_character_spacing_04.pdf")

    def test_chunk_character_spacing_05(self) -> None:

        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            Chunk(
                "Lorem Ipsum",
                border_color=X11Color.RED,
                border_width_top=1,
                border_width_right=1,
                border_width_bottom=1,
                border_width_left=1,
                character_spacing=0.5,
            )
        )

        TestCase.write(what=d, where_to="test_chunk_character_spacing_05.pdf")

    def test_chunk_character_spacing_06(self) -> None:

        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            Chunk(
                "Lorem Ipsum",
                border_color=X11Color.RED,
                border_width_top=1,
                border_width_right=1,
                border_width_bottom=1,
                border_width_left=1,
                character_spacing=0.6,
            )
        )

        TestCase.write(what=d, where_to="test_chunk_character_spacing_06.pdf")

    def test_chunk_character_spacing_07(self) -> None:

        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            Chunk(
                "Lorem Ipsum",
                border_color=X11Color.RED,
                border_width_top=1,
                border_width_right=1,
                border_width_bottom=1,
                border_width_left=1,
                character_spacing=0.7,
            )
        )

        TestCase.write(what=d, where_to="test_chunk_character_spacing_07.pdf")

    def test_chunk_character_spacing_08(self) -> None:

        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            Chunk(
                "Lorem Ipsum",
                border_color=X11Color.RED,
                border_width_top=1,
                border_width_right=1,
                border_width_bottom=1,
                border_width_left=1,
                character_spacing=0.8,
            )
        )

        TestCase.write(what=d, where_to="test_chunk_character_spacing_08.pdf")

    def test_chunk_character_spacing_09(self) -> None:

        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            Chunk(
                "Lorem Ipsum",
                border_color=X11Color.RED,
                border_width_top=1,
                border_width_right=1,
                border_width_bottom=1,
                border_width_left=1,
                character_spacing=0.9,
            )
        )

        TestCase.write(what=d, where_to="test_chunk_character_spacing_09.pdf")

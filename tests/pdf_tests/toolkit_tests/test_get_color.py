import random
import typing

from borb.pdf import (
    Document,
    Page,
    PageLayout,
    SingleColumnLayout,
    Paragraph,
    Image,
    X11Color,
    Lipsum,
    GetColors,
)
from borb.pdf.toolkit.pipeline import Pipeline
from borb.pdf.toolkit.source.operator.source import Source
from tests.test_case import TestCase


class TestGetColor(TestCase):

    def test_get_color(self) -> None:

        # step 1: build PDF
        random.seed(0)
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            Paragraph(
                Lipsum.generate_lorem_ipsum(32),
                font_size=20,
                font_color=X11Color.PRUSSIAN_BLUE,
            )
        )
        l.append_layout_element(
            Image(
                bytes_path_pil_image_or_url="https://images.unsplash.com/photo-1732130318657-c8740c0f5215",
                size=(128, 128),
            )
        )
        l.append_layout_element(Paragraph(Lipsum.generate_lorem_ipsum(512)))
        TestCase.write(what=d, where_to="test_get_color.pdf")

        # step 2: read PDF
        reopened: typing.Optional[Document] = TestCase.read("test_get_color.pdf")
        assert reopened is not None

        # step 3: process
        colors = Pipeline(
            [
                Source(),
                GetColors(),
            ]
        ).process(reopened)

        # step 4: check some stuff
        assert 0 in colors
        assert isinstance(colors[0], dict)
        assert len(colors[0]) > 0
        print(colors[0])

import random
import typing

from borb.pdf import (
    Document,
    Page,
    SingleColumnLayout,
    Paragraph,
    Lipsum,
    PageLayout,
    Source,
    Pipeline,
    SquareAnnotation,
    X11Color,
)
from borb.pdf.toolkit.sink.regex import Regex
from tests.test_case import TestCase


class TestRegex(TestCase):

    def test_regex(self) -> None:

        # step 1: build PDF
        d: Document = Document()

        # add Page
        p: Page = Page()
        d.append_page(p)

        # add SingleColumnLayout
        l: PageLayout = SingleColumnLayout(p)

        # add Paragraph(s)
        random.seed(0)
        for _ in range(0, 5):
            l.append_layout_element(
                Paragraph(
                    Lipsum.generate_lorem_ipsum(512),
                    font_size=12,
                )
            )

        # store
        TestCase.write(what=d, where_to="test_regex.pdf")

        # step 2: read PDF
        reopened: typing.Optional[Document] = TestCase.read("test_regex.pdf")
        assert reopened is not None

        # step 3: process
        rectangles = Pipeline(
            [
                Source(),
                Regex(pattern="[qQ]uam"),
            ]
        ).process(reopened)

        # assert
        assert len(rectangles) == 1

        # step 4: mark
        for i, m in enumerate(rectangles[0]):
            for x, y, w, h in m.rectangles:
                SquareAnnotation(stroke_color=X11Color.RED, size=(w, h)).paint(
                    available_space=(x, y, w, h), page=reopened.get_page(0)
                )

        # store
        TestCase.write(what=reopened, where_to="test_regex_marked.pdf")

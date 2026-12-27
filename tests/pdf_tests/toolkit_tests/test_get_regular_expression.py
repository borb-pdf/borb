import random
import typing
import unittest

from borb.pdf import (
    Document,
    Page,
    PageLayout,
    SingleColumnLayout,
    Paragraph,
    X11Color,
    Lipsum,
)
from borb.pdf.toolkit.pipeline import Pipeline
from borb.pdf.toolkit.sink.get_regular_expression import GetRegularExpression, MatchType
from borb.pdf.toolkit.source.operator.source import Source
from tests.test_case import TestCase


class TestGetRegularExpression(unittest.TestCase):

    def test_get_regular_expression(self) -> None:

        # step 1: build PDF
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        l: PageLayout = SingleColumnLayout(p)

        # generate title
        random.seed(0)
        l.append_layout_element(
            Paragraph(
                Lipsum.generate_lorem_ipsum(32),
                font_size=20,
                font_color=X11Color.PRUSSIAN_BLUE,
            )
        )

        # generate text
        l.append_layout_element(Paragraph(Lipsum.generate_lorem_ipsum(512)))
        TestCase.write(what=d, where_to="test_get_regular_expression.pdf")

        # step 2: read PDF
        reopened: typing.Optional[Document] = TestCase.read(
            "test_get_regular_expression.pdf"
        )
        assert reopened is not None

        # step 3: process
        matches: typing.List[MatchType] = Pipeline(
            [Source(), GetRegularExpression(pattern="philosophos .* esset")]
        ).process(reopened)

        # step 4: check some stuff
        assert len(matches) == 1
        assert 0 in matches
        assert len(matches[0]) == 2
        # Text event bounds retain fractional point measurements.
        expected = [(385, 668, 64.032, 12), (454, 668, 39.348, 12)]
        actual = matches[0][0].bounding_boxes
        self.assertEqual(len(actual), len(expected))
        for actual_box, expected_box in zip(actual, expected):
            for actual_value, expected_value in zip(actual_box, expected_box):
                self.assertAlmostEqual(actual_value, expected_value, places=3)

import pathlib
import tempfile

from borb.pdf import (
    Document,
    Event,
    Page,
    PDF,
    Pipeline,
    Sink,
    Source,
    Standard14Fonts,
    X11Color,
)
from borb.pdf.primitives import name
from borb.pdf.toolkit.sink.draw_bounding_boxes import DrawBoundingBoxes
from borb.pdf.toolkit.source.event.shape_stroke_event import ShapeStrokeEvent
from tests.test_case import TestCase


class _CollectStrokeEvents(Sink):
    """Collect strokes from the saved PDF for precise geometry checks."""

    def __init__(self) -> None:
        """Initialize an empty list of stroke events."""
        super().__init__()
        self.__strokes: list[ShapeStrokeEvent] = []

    def get_output(self) -> list[ShapeStrokeEvent]:
        """Return the collected strokes."""
        return self.__strokes

    def process(self, event: Event) -> None:
        """Record each stroke event."""
        if isinstance(event, ShapeStrokeEvent):
            self.__strokes.append(event)


class TestDrawBoundingBoxes(TestCase):
    def test_draw_bounding_boxes(self) -> None:
        # Construct a reproducible input rather than relying on a separate corpus.
        document = Document()
        page = Page()
        document.append_page(page)
        page["Resources"][name("Font")] = {name("F1"): Standard14Fonts.get("Courier")}

        # Courier has a 600-unit glyph advance. Explicit positions and sizes
        # make the expected bounding boxes independent of layout calculations.
        page["Contents"]["DecodedBytes"] = bytearray(
            b"BT /F1 20 Tf 1 0 0 1 72 730 Tm (FIRST) Tj\n"
            b"1 0 0 1 72 690 Tm ( ) Tj\n"
            b"/F1 16 Tf 1 0 0 1 110 655 Tm (SECOND) Tj\n"
            b"/F1 25 Tf 1 0 0 1 180 610 Tm (THIRD) Tj\n"
            b"/F1 18 Tf 1 0 0 1 210 565 Tm (FOURTH) Tj ET\n"
        )

        # Exercise the existing-document workflow, just as the original test did.
        with tempfile.TemporaryDirectory() as directory:
            source = pathlib.Path(directory) / "source.pdf"
            PDF.write(what=document, where_to=source)
            reopened = PDF.read(where_from=source)
        self.assertIsNotNone(reopened)
        assert reopened is not None

        # Blank events must not affect the zero-based indices of visible text.
        Pipeline(
            [Source(), DrawBoundingBoxes(text_event_indices_to_mark=[0, 2])]
        ).process(reopened.get_page(0))
        self.write(what=reopened, where_to="test_draw_bounding_boxes.pdf")

        # Verify the exact shapes in the serialized PDF, in addition to the
        # visual comparison. FIRST and THIRD must be the only marked strings.
        result = self.read("test_draw_bounding_boxes.pdf")
        self.assertIsNotNone(result)
        assert result is not None
        strokes = Pipeline([Source(), _CollectStrokeEvents()]).process(
            result.get_page(0)
        )
        self.assertEqual(len(strokes), 2)
        expected = [(72, 730, 60, 20), (180, 610, 75, 25)]
        for stroke, bounds in zip(strokes, expected):
            self.assertEqual(
                stroke.get_stroke_color().to_rgb_color().to_hex_str(),
                X11Color.RED.to_rgb_color().to_hex_str(),
            )
            actual = (
                stroke.get_x(),
                stroke.get_y(),
                stroke.get_width(),
                stroke.get_height(),
            )
            for actual_value, expected_value in zip(actual, bounds):
                self.assertAlmostEqual(actual_value, expected_value, places=3)

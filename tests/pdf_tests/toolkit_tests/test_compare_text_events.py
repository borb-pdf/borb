import json
import pathlib

from borb.pdf import Event, PDF, Pipeline, Sink, Source
from borb.pdf.toolkit.source.event.text_event import TextEvent
from tests import corpus_test_case


def _glyph_positions(
    text: str, width: float, x: float, y: float
) -> list[tuple[int, int]]:
    """Estimate glyph positions by distributing characters across a text run."""
    return [(int(x + i * (width / len(text))), int(y)) for i in range(len(text))]


class _CollectGlyphPositions(Sink):
    """Collect estimated glyph positions from text events."""

    def __init__(self) -> None:
        """Initialize the position collection."""
        super().__init__()
        self._positions: list[tuple[int, int]] = []

    def get_output(self) -> list[tuple[int, int]]:
        """Return the collected positions."""
        return self._positions

    def process(self, event: Event) -> None:
        """Collect positions from a text event."""
        if isinstance(event, TextEvent):
            self._positions.extend(
                _glyph_positions(
                    text=event.get_text(),
                    width=int(event.get_width()),
                    x=int(event.get_x()),
                    y=int(event.get_y()),
                )
            )


class TestCompareTextEvents(corpus_test_case.CorpusTestCase):
    """Check extracted glyph positions against first-page corpus references."""

    _TOLERANCE = 10

    def _test_against_file(self, pdf_file: pathlib.Path) -> bool:
        """Return whether each reference glyph position has a nearby match."""
        document = PDF.read(where_from=pdf_file)
        if document is None:
            return False

        ops_file = pdf_file.parent.parent / "first-page-ops" / f"{pdf_file.stem}.json"
        reference = [
            position
            for op in json.loads(ops_file.read_text(encoding="utf-8"))
            for position in _glyph_positions(
                text=op["text"], width=op["width"], x=op["x"], y=op["y"]
            )
        ]
        actual: list[tuple[int, int]] = Pipeline(
            [Source(), _CollectGlyphPositions()]
        ).process(document.get_page(0))

        if not reference:
            return not actual

        return all(
            any(
                abs(actual_x - expected_x) <= self._TOLERANCE
                and abs(actual_y - expected_y) <= self._TOLERANCE
                for actual_x, actual_y in actual
            )
            for expected_x, expected_y in reference
        )

    def test_against_corpus(self) -> None:
        """Run the glyph position check through the shared corpus runner."""
        super().test_against_corpus()

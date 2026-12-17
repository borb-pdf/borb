import pathlib
import unittest

from borb.pdf import PDF
from tests.test_case import TestCase
from borb.pdf.toolkit.pipeline import Pipeline
from borb.pdf.toolkit.sink.get_images import GetImages
from borb.pdf.toolkit.source.operator.source import Source


class TestReportImageCoverage(TestCase):

    # fmt: off
    CORPUS_DIR: pathlib.Path = pathlib.Path("/home/joris-schellekens/Code/borb-pdf-corpus/")
    FIRST_PAGE_PDF_DIR: pathlib.Path = CORPUS_DIR / "first-page-pdf"
    # fmt: on

    def test_report_image_coverage(self):

        from borb.pdf.toolkit.sink.sink import Sink
        from borb.pdf.toolkit.source.event.image_event import ImageEvent

        class CountImageEvents(Sink):
            def __init__(self) -> None:
                super().__init__()
                self.count = 0

            def process(self, event) -> None:
                if isinstance(event, ImageEvent):
                    self.count += 1

        # Same numbered range as the earlier benchmark.
        # Remove the filter to score the entire first-page corpus.
        paths = sorted(
            path
            for path in self.FIRST_PAGE_PDF_DIR.glob("*.pdf")
            if path.stem.isdigit() and int(path.stem) <= 300
        )
        self.assertTrue(paths, "No corpus PDFs found")

        passed = 0
        with_images = 0
        no_image_events = 0
        source_errors: list[str] = []
        failures: list[str] = []
        known_exceptions = [
            "0025.pdf",
            "0028.pdf",
            "0046.pdf",
            "0051.pdf",
            "0135.pdf",
            "0139.pdf",
            "0166.pdf",
            "0237.pdf",
            "0269.pdf",
            "0275.pdf",
            "0289.pdf",
            "0299.pdf",
        ]

        for i, path in enumerate(paths):
            print(f"processing {i}/{len(paths)} {path.name}")
            if path.name in known_exceptions:
                continue
            counter = CountImageEvents()
            try:
                doc = PDF.read(where_from=path)
                if doc is None:
                    raise ValueError("PDF.read returned None")
                Pipeline([Source(), counter]).process(doc)
            except Exception as exc:
                source_errors.append(f"{path.name}: {type(exc).__name__}")
                continue

            if counter.count == 0:
                no_image_events += 1
                continue

            with_images += 1
            try:
                images = Pipeline([Source(), GetImages()]).process(doc)
                decoded = len(images.get(0, []))
            except Exception as exc:
                failures.append(f"{path.name}: {type(exc).__name__}")
                continue

            if decoded == counter.count:
                passed += 1
            else:
                failures.append(f"{path.name}: {decoded}/{counter.count} images")

        if with_images:
            print(f"Coverage: {passed}/{with_images} ({passed / with_images:.1%})")
        else:
            print("Coverage: n/a (no pages with image events)")

        print(f"Scanned: {len(paths)}")
        print(f"No image events: {no_image_events}")
        print(f"Skipped: {len(known_exceptions)}")
        print(
            f"Source errors ({len(source_errors)}): {', '.join(source_errors) or 'none'}"
        )
        print(f"Decode failures ({len(failures)}): {', '.join(failures) or 'none'}")

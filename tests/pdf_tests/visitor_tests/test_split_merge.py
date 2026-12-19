import pathlib
import tempfile
import unittest
import zlib

from borb.pdf import PDF, Document, Page
from borb.pdf.primitives import stream


class TestSplitMerge(unittest.TestCase):
    """Check that splitting and merging pages preserves their content streams."""

    def test_split_merge_preserves_stream_filters(self) -> None:
        """Keep unfiltered and Flate-compressed page content readable after a merge."""
        document = Document()
        raw = b"q 0 0 1 rg 20 20 40 40 re f Q\n"
        compressed = zlib.compress(b"q 1 0 0 rg 30 30 40 40 re f Q\n")
        for data, filtered in ((raw, False), (compressed, True)):
            page = Page()
            contents = stream()
            if not filtered:
                contents.pop("Filter")
            contents["Bytes"] = data
            page["Contents"] = contents
            document.append_page(page)

        with tempfile.TemporaryDirectory() as directory:
            folder = pathlib.Path(directory)
            input_pdf = folder / "input.pdf"
            PDF.write(what=document, where_to=input_pdf)

            original = PDF.read(where_from=input_pdf)
            assert original is not None
            merged = Document()
            for index in range(original.get_number_of_pages()):
                output = folder / f"part-{index}.pdf"
                part = Document()
                part.append_page(original.get_page(index))
                PDF.write(what=part, where_to=output)
                reopened_part = PDF.read(where_from=output)
                assert reopened_part is not None
                merged.append_page(reopened_part.get_page(0))

            output_pdf = folder / "merged.pdf"
            PDF.write(what=merged, where_to=output_pdf)
            reopened = PDF.read(where_from=output_pdf)
            assert reopened is not None

        self.assertEqual(reopened.get_number_of_pages(), 2)
        unfiltered = reopened.get_page(0)["Contents"]
        flate = reopened.get_page(1)["Contents"]
        self.assertNotIn("Filter", unfiltered)
        self.assertEqual(unfiltered["Bytes"], raw)
        self.assertEqual(flate["Filter"], "FlateDecode")
        self.assertEqual(flate["Bytes"], compressed)

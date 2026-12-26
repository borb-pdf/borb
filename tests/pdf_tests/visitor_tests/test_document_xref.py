import pathlib

from borb.pdf import PDF, Document, Page
from borb.pdf.primitives import name, reference
from tests.test_case import TestCase


class TestDocumentXRef(TestCase):
    """Check cross-reference offsets in newly written and rewritten PDFs."""

    def _assert_xref_offsets(self, pdf_file: pathlib.Path, size: int) -> None:
        """Check that each in-use row points to the object it indexes."""
        data = pdf_file.read_bytes()
        xref_offset = int(data.rsplit(b"startxref\n", 1)[1].splitlines()[0])
        xref, _ = data[xref_offset:].split(b"trailer", 1)
        header, subsection, *entries = xref.splitlines()

        self.assertEqual(header, b"xref")
        self.assertEqual(subsection, f"0 {size}".encode("ascii"))
        self.assertEqual(len(entries), size)
        self.assertEqual(entries[0].split(), [b"0000000000", b"65535", b"f"])
        for object_nr, entry in enumerate(entries[1:], start=1):
            offset, generation, flag = entry.split()
            self.assertEqual(flag, b"n")
            object_header = f"{object_nr} {int(generation)} obj".encode("ascii")
            self.assertTrue(
                data.startswith(object_header, int(offset)),
                f"xref row {object_nr} points to the wrong object",
            )

    def test_round_trip_writes_object_zero_once(self) -> None:
        """Preserve the table size and object offsets when reusing an existing xref."""
        document = Document()
        document.append_page(Page())

        original = TestCase.get_assets_dir() / "test_document_xref_original.pdf"
        rewritten = TestCase.get_assets_dir() / "test_document_xref_rewritten.pdf"
        PDF.write(what=document, where_to=original)
        loaded = PDF.read(where_from=original)
        assert loaded is not None
        self.assertEqual(loaded["XRef"][0].get_object_nr(), 0)
        size = int(loaded["Trailer"]["Size"])
        self._assert_xref_offsets(pdf_file=original, size=size)

        PDF.write(what=loaded, where_to=rewritten)
        self._assert_xref_offsets(pdf_file=rewritten, size=size)

        reopened = PDF.read(where_from=rewritten)
        assert reopened is not None
        self.assertEqual(reopened.get_number_of_pages(), 1)

    def test_round_trip_writes_shuffled_xref(self) -> None:
        """Write rows by object number, including missing and free entries."""
        document = Document()
        document.append_page(Page())

        original = (
            TestCase.get_assets_dir() / "test_document_xref_shuffled_original.pdf"
        )
        rewritten = (
            TestCase.get_assets_dir() / "test_document_xref_shuffled_rewritten.pdf"
        )
        PDF.write(what=document, where_to=original)
        loaded = PDF.read(where_from=original)
        assert loaded is not None

        # Simulate the order of entries from several XRef sections.
        xref = loaded["XRef"]
        xref.reverse()
        size = max(ref.get_object_nr() for ref in xref) + 1

        # Leave a gap, add a used object with a non-zero generation, and
        # add a free object. Neither the order nor the number of entries
        # determines the object numbers in the table.
        xref.append(
            reference(
                object_nr=size + 2,
                generation_nr=3,
                referenced_object={name("Test"): True},
            )
        )
        xref.append(reference(object_nr=size + 1, generation_nr=7, is_in_use=False))
        loaded["Trailer"][name("Prev")] = 123
        loaded["Trailer"][name("XRefStm")] = 456

        PDF.write(what=loaded, where_to=rewritten)

        data = rewritten.read_bytes()
        offset = int(data.rsplit(b"startxref\n", 1)[1].splitlines()[0])
        table, _ = data[offset:].split(b"trailer", 1)
        header, subsection, *entries = table.splitlines()
        self.assertEqual(header, b"xref")
        self.assertEqual(subsection, f"0 {size + 3}".encode("ascii"))
        self.assertEqual(len(entries), size + 3)
        self.assertEqual(entries[0].split(), [f"{size:010d}".encode(), b"65535", b"f"])
        self.assertEqual(
            entries[size].split(),
            [f"{size + 1:010d}".encode(), b"65535", b"f"],
        )
        self.assertEqual(entries[size + 1].split(), [b"0000000000", b"00007", b"f"])
        self.assertEqual(entries[size + 2].split()[1:], [b"00003", b"n"])

        for object_nr, entry in enumerate(entries[1:], start=1):
            byte_offset, generation, flag = entry.split()
            if flag == b"n":
                object_header = f"{object_nr} {int(generation)} obj".encode("ascii")
                self.assertTrue(data.startswith(object_header, int(byte_offset)))

        reopened = PDF.read(where_from=rewritten)
        assert reopened is not None
        self.assertEqual(reopened.get_number_of_pages(), 1)
        self.assertEqual(reopened["Trailer"]["Size"], size + 3)
        self.assertNotIn("Prev", reopened["Trailer"])
        self.assertNotIn("XRefStm", reopened["Trailer"])

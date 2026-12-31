import pathlib

from borb.pdf import Document, PDF, Page
from borb.pdf.primitives import name
from tests.test_case import TestCase


class TestDocumentFiles(TestCase):
    """Check that document-level file attachments preserve names and bytes."""

    def test_empty_document(self) -> None:
        self.assertEqual(Document().get_files(), {})

    def test_append_file(self) -> None:
        document = Document()
        self.assertIs(document.append_file("hello.txt", b"Hello"), document)
        document.append_file("empty.txt", b"")
        self.assertEqual(
            document.get_files(), {"hello.txt": b"Hello", "empty.txt": b""}
        )

    def test_duplicate_name(self) -> None:
        document = Document().append_file("hello.txt", b"Hello")
        with self.assertRaises(ValueError):
            document.append_file("hello.txt", b"Other")
        self.assertEqual(document.get_files(), {"hello.txt": b"Hello"})

    def test_unicode_and_binary_round_trip(self) -> None:
        files = {
            "Page": b"PDF keyword",
            "bytes.bin": bytes(range(256)),
            "資料 (draft) \\ café € 📎.pdf": b"unicode",
            "🐦.txt": b"bird",
            "Ａ.txt": b"fullwidth",
            "\u00a0.txt": b"nonbreaking space",
            "þÿ.txt": b"BOM-like prefix",
            "empty.txt": b"",
        }
        document = Document().append_page(Page())
        for filename, payload in files.items():
            document.append_file(filename, payload)

        path = self.get_assets_dir() / "test_document_files_unicode.pdf"
        PDF.write(what=document, where_to=path)
        loaded = PDF.read(where_from=path)
        assert loaded is not None
        self.assertEqual(loaded.get_files(), files)
        self.assertEqual(
            list(loaded.get_files()),
            [
                "Page",
                "bytes.bin",
                "empty.txt",
                "\u00a0.txt",
                "þÿ.txt",
                "資料 (draft) \\ café € 📎.pdf",
                "🐦.txt",
                "Ａ.txt",
            ],
        )

        # The writer does not change ordinary Python filenames into hex strings.
        self.assertEqual(document.get_files(), files)

        # Appending after reading must also rebuild the cross-reference table.
        loaded.append_file("new.txt", b"new")
        path = self.get_assets_dir() / "test_document_files_appended.pdf"
        PDF.write(what=loaded, where_to=path)
        reopened = PDF.read(where_from=path)
        assert reopened is not None
        self.assertEqual(reopened.get_files(), {**files, "new.txt": b"new"})

    def test_preserve_other_name_trees(self) -> None:
        page = Page()
        document = Document().append_page(page)
        document["Trailer"]["Root"][name("Names")] = {
            name("Dests"): {name("Names"): ["destination", [page, name("Fit")]]}
        }
        document.append_file("file.txt", b"content")
        path = self.get_assets_dir() / "test_document_files_other_name_tree.pdf"
        PDF.write(what=document, where_to=path)
        reopened = PDF.read(where_from=path)
        assert reopened is not None
        self.assertEqual(reopened.get_files(), {"file.txt": b"content"})
        self.assertEqual(
            reopened["Trailer"]["Root"]["Names"]["Dests"]["Names"][0], "destination"
        )

    def test_read_nested_name_trees(self) -> None:
        files = {
            "01.txt": b"one",
            "02.txt": b"two",
            "éuro€.txt": b"euro",
            "\u00a0.txt": b"NBSP",
        }
        # Synthetic independent PDFs from pypdf, with the second saved by MuPDF
        # using compressed objects. Their display filenames intentionally coincide.
        for fixture in ("embedded-files-nested.pdf", "embedded-files-compressed.pdf"):
            with self.subTest(fixture=fixture):
                path = pathlib.Path(__file__).with_name("fixtures") / fixture
                loaded = PDF.read(where_from=path)
                assert loaded is not None
                self.assertEqual(loaded.get_files(), files)

                # The name-tree keys are distinct from the shared display filename.
                path = self.get_assets_dir() / (fixture + "_rewritten.pdf")
                PDF.write(what=loaded, where_to=path)
                reopened = PDF.read(where_from=path)
                assert reopened is not None
                self.assertEqual(reopened.get_files(), files)
                pairs = reopened["Trailer"]["Root"]["Names"]["EmbeddedFiles"]["Names"]
                self.assertEqual(
                    [specification["UF"] for specification in pairs[1::2]],
                    ["shared.txt"] * len(files),
                )

                reopened.append_file("new.txt", b"new")
                path = self.get_assets_dir() / (fixture + "_appended.pdf")
                PDF.write(what=reopened, where_to=path)
                appended = PDF.read(where_from=path)
                assert appended is not None
                self.assertEqual(appended.get_files(), {**files, "new.txt": b"new"})

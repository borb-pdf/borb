#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Verify native encrypted PDF reads against independent fixtures."""

import builtins
import importlib.util
import io
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

from borb.pdf import PDF, Document, Page
from borb.pdf.primitives import hexstr
from borb.pdf.visitor.read.compression.decode_stream import decode_stream
from borb.pdf.visitor.read.security.security_handler import SecurityHandler


class TestReadEncrypted(unittest.TestCase):
    """Cover both xref formats, passwords, and the unencrypted path."""

    _FIXTURES = pathlib.Path(__file__).with_name("fixtures")

    def test_object_context_follows_nested_references(self) -> None:
        """Use the indirect object's identity for its strings and stream."""
        # The mock handles authentication and records the identity used to decrypt
        # each value. The PDF reader still has to resolve the actual references.
        objects = (
            (0, b"<< /Type /Catalog /Pages 2 0 R >>"),
            (0, b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>"),
            (
                0,
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 100 100] /Contents 4 2 R >>",
            ),
            (
                2,
                b"<< /Length 6 0 R /Label (stream-dict) >>\nstream\npayload\nendstream",
            ),
            (0, b"<< /Before (before) /Nested 7 3 R /After <6166746572> >>"),
            (0, b"7"),
            (3, b"(nested)"),
            (0, b"<< /Filter /Standard /Label (encryption-dictionary) >>"),
        )
        data = bytearray(b"%PDF-1.6\n")
        xref = bytearray(b"xref\n0 9\n0000000000 65535 f \n")
        for object_nr, (generation_nr, value) in enumerate(objects, start=1):
            xref.extend(f"{len(data):010d} {generation_nr:05d} n \n".encode("ascii"))
            data.extend(f"{object_nr} {generation_nr} obj\n".encode("ascii"))
            data.extend(value + b"\nendobj\n")
        xref_offset = len(data)
        data.extend(xref)
        data.extend(b"trailer\n<< /Size 9 /Root 1 0 R /Info 5 0 R /Encrypt 8 0 R >>\n")
        data.extend(f"startxref\n{xref_offset}\n%%EOF\n".encode("ascii"))

        with patch.object(
            SecurityHandler, "_get_cipher_names", return_value=("FixtureCipher",)
        ):
            handler = SecurityHandler(
                encryption={
                    "CF": {"Fixture": {"CFM": "FixtureCipher"}},
                    "StmF": "Fixture",
                    "StrF": "Fixture",
                }
            )
            with tempfile.TemporaryDirectory() as directory:
                path = pathlib.Path(directory) / "nested.pdf"
                path.write_bytes(data)
                with patch.object(
                    SecurityHandler, "get_security_handler", return_value=handler
                ), patch.object(
                    handler, "_decrypt", side_effect=lambda **kwargs: kwargs["data"]
                ) as decrypt:
                    document = PDF.read(path, password="fixture")
                with patch.object(
                    SecurityHandler, "get_security_handler", return_value=handler
                ), patch.object(
                    handler, "_decrypt", side_effect=ValueError("parse error")
                ), self.assertRaisesRegex(
                    ValueError, "parse error"
                ):
                    PDF.read(path, password="fixture")

        assert document is not None
        calls = {
            call.kwargs["data"]: (
                call.kwargs["object_nr"],
                call.kwargs["generation_nr"],
            )
            for call in decrypt.call_args_list
        }
        self.assertEqual(
            calls,
            {
                b"stream-dict": (4, 2),
                b"payload": (4, 2),
                b"before": (5, 0),
                b"nested": (7, 3),
                b"after": (5, 0),
            },
        )
        self.assertEqual(decrypt.call_count, len(calls))
        self.assertIsNone(handler.object_nr)
        self.assertIsNone(handler.generation_nr)

    @unittest.skipUnless(
        importlib.util.find_spec("cryptography"), "Install borb[encryption]."
    )
    def test_read_aes256(self) -> None:
        """Authenticate, decrypt strings and streams, and refuse plaintext output."""
        for fixture in ("aes256-table.pdf", "aes256-xref-stream.pdf"):
            path = self._FIXTURES / fixture
            for password in ("read-secret", "owner-secret"):
                with self.subTest(fixture=fixture, password=password):
                    doc = PDF.read(path, password=password)
                    assert doc is not None
                    self.assertEqual(doc.get_number_of_pages(), 1)
                    self.assertEqual(doc.get_title(), "Protected title")
                    subject = doc.get_subject()
                    self.assertIsInstance(subject, hexstr)
                    assert isinstance(subject, hexstr)
                    self.assertEqual(subject.to_bytes(), b"\x00\x01\xff\xfe")
                    content = doc.get_page(0)["Contents"]
                    self.assertEqual(
                        decode_stream(content)["DecodedBytes"],
                        b"q 0 0 1 rg 20 20 40 40 re f Q\n",
                    )
                    metadata = doc["Trailer"]["Root"]["Metadata"]
                    self.assertEqual(
                        decode_stream(metadata)["DecodedBytes"],
                        b"<fixture>metadata</fixture>",
                    )
                    output = io.BytesIO()
                    with self.assertRaises(NotImplementedError):
                        PDF.write(what=doc, where_to=output)
                    self.assertEqual(output.getvalue(), b"")
            for invalid_password in (None, "wrong"):
                with self.subTest(fixture=fixture, invalid_password=invalid_password):
                    with self.assertRaisesRegex(ValueError, "password"):
                        PDF.read(path, password=invalid_password)

    @unittest.skipUnless(
        importlib.util.find_spec("cryptography"), "Install borb[encryption]."
    )
    def test_read_aes256_with_empty_user_password(self) -> None:
        """Open an encrypted document whose user password is empty."""
        doc = PDF.read(self._FIXTURES / "aes256-empty-password.pdf")
        assert doc is not None
        self.assertEqual(doc.get_number_of_pages(), 1)

    @unittest.skipUnless(
        importlib.util.find_spec("cryptography"), "Install borb[encryption]."
    )
    def test_read_legacy_security_handlers(self) -> None:
        """Read AES-128, AES-256 revision 5, and RC4 with either password."""
        fixtures = (
            ("aes128-r4.pdf", "read-secret"),
            ("aes256-r5.pdf", "read-secret"),
            ("rc4-r2.pdf", "read-secret"),
            ("rc4-r3.pdf", "read-secret"),
            ("rc4-r4.pdf", "read-secret"),
            ("mixed-r4.pdf", "café€"),
        )
        for filename, user_password in fixtures:
            path = self._FIXTURES / filename
            for password in (user_password, "owner-secret"):
                with self.subTest(fixture=filename, password=password):
                    doc = PDF.read(path, password=password)
                    assert doc is not None
                    self.assertEqual(doc.get_number_of_pages(), 1)
                    title = doc.get_title()
                    assert isinstance(title, hexstr)
                    self.assertEqual(title.to_bytes(), b"Protected title")
                    self.assertEqual(
                        decode_stream(doc.get_page(0)["Contents"])["DecodedBytes"],
                        b"q 0 0 1 rg 20 20 40 40 re f Q\n",
                    )
                    if filename == "mixed-r4.pdf":
                        metadata = doc["Trailer"]["Root"]["Metadata"]
                        self.assertEqual(
                            decode_stream(metadata)["DecodedBytes"],
                            b"<fixture>metadata</fixture>",
                        )
                    with self.assertRaises(NotImplementedError):
                        PDF.write(what=doc, where_to=io.BytesIO())
            for wrong_password in (None, "wrong"):
                with self.subTest(fixture=filename, password=wrong_password):
                    with self.assertRaisesRegex(ValueError, "password"):
                        PDF.read(path, password=wrong_password)

    def test_reject_unsupported_encryption(self) -> None:
        """Reject an unsupported handler before requiring a crypto dependency."""
        data = (self._FIXTURES / "aes128-r4.pdf").read_bytes()
        modified = data.replace(b"/V 4 ", b"/V 3 ", 1)
        self.assertNotEqual(data, modified)
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "unsupported.pdf"
            path.write_bytes(modified)
            with patch.dict(sys.modules, {"cryptography": None}):
                with self.assertRaisesRegex(NotImplementedError, "version or revision"):
                    PDF.read(path, password="read-secret")

    def test_require_crypto_only_for_encrypted_input(self) -> None:
        """Allow plain reads without installing the encryption extra."""
        with tempfile.TemporaryDirectory() as directory:
            plain = pathlib.Path(directory) / "plain.pdf"
            doc = Document()
            doc.append_page(Page())
            PDF.write(what=doc, where_to=plain)
            ordinary_import = builtins.__import__

            def without_crypto(name, *args, **kwargs):
                if name.startswith("cryptography"):
                    raise ModuleNotFoundError(name="cryptography")
                return ordinary_import(name, *args, **kwargs)

            with patch("builtins.__import__", side_effect=without_crypto):
                reopened = PDF.read(plain)
                assert reopened is not None
                self.assertEqual(reopened.get_number_of_pages(), 1)
                with self.assertRaisesRegex(ImportError, r"borb\[encryption\]"):
                    PDF.read(
                        self._FIXTURES / "aes256-table.pdf", password="read-secret"
                    )

    @unittest.skipUnless(
        importlib.util.find_spec("cryptography"), "Install borb[encryption]."
    )
    def test_reject_inconsistent_permissions(self) -> None:
        """Reject an encryption dictionary inconsistent with its permissions block."""
        data = (self._FIXTURES / "aes256-table.pdf").read_bytes()
        modified = data.replace(b"/P -1028 ", b"/P -1032 ", 1)
        self.assertNotEqual(data, modified)
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "invalid-permissions.pdf"
            path.write_bytes(modified)
            with self.assertRaisesRegex(ValueError, "permissions block"):
                PDF.read(path, password="read-secret")

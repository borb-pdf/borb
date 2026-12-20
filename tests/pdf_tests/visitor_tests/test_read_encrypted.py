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


class TestReadEncrypted(unittest.TestCase):
    """Cover both xref formats, passwords, and the unencrypted path."""

    _FIXTURES = pathlib.Path(__file__).with_name("fixtures")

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

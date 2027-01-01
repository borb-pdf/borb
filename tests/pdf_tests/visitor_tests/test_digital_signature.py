#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Verify signed PDFs, including byte-range coverage and tamper detection."""

import datetime
import importlib.util
import io
import shutil
import subprocess
import unittest

from borb.pdf import Document, PDF, Page, Paragraph, SingleColumnLayout, TextBox
from borb.pdf.primitives import hexstr
from tests.test_case import TestCase


@unittest.skipUnless(
    importlib.util.find_spec("cryptography"), "Install borb[encryption]."
)
class TestDigitalSignature(TestCase):
    __pkcs12_data: bytes
    __ca_pem: bytes

    @classmethod
    def setUpClass(cls) -> None:
        from cryptography import x509  # type: ignore[import-not-found]
        from cryptography.hazmat.primitives import hashes, serialization  # type: ignore[import-not-found]
        from cryptography.hazmat.primitives.asymmetric import rsa  # type: ignore[import-not-found]
        from cryptography.hazmat.primitives.serialization import pkcs12  # type: ignore[import-not-found]
        from cryptography.x509.oid import NameOID  # type: ignore[import-not-found]

        now = datetime.datetime.now(datetime.timezone.utc)
        ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "borb test CA")])
        ca = (
            x509.CertificateBuilder()
            .subject_name(ca_name)
            .issuer_name(ca_name)
            .public_key(ca_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=1))
            .add_extension(
                x509.BasicConstraints(ca=True, path_length=None), critical=True
            )
            .sign(ca_key, hashes.SHA256())
        )
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        certificate = (
            x509.CertificateBuilder()
            .subject_name(
                x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "borb test signer")])
            )
            .issuer_name(ca_name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=1))
            .sign(ca_key, hashes.SHA256())
        )
        cls.__pkcs12_data = pkcs12.serialize_key_and_certificates(
            b"borb test signer",
            key,
            certificate,
            [ca],
            serialization.BestAvailableEncryption(b"test-password"),
        )
        cls.__ca_pem = ca.public_bytes(serialization.Encoding.PEM)

    @staticmethod
    def __make_document() -> Document:
        document = Document()
        page = Page()
        document.append_page(page)
        SingleColumnLayout(page).append_layout_element(Paragraph("Signed with borb."))
        document["Trailer"]["Info"]["Title"] = "Original title"
        return document

    def __get_der_signature(self, contents: hexstr) -> bytes:
        # The PDF reserves room using trailing zero bytes. Read the actual
        # ASN.1 sequence length; do not strip possibly meaningful zero bytes.
        data = contents.to_bytes()
        self.assertEqual(data[0], 0x30)
        if data[1] < 128:
            end = 2 + data[1]
        else:
            width = data[1] & 127
            end = 2 + width + int.from_bytes(data[2 : 2 + width], "big")
        self.assertEqual(data[end:], b"\0" * (len(data) - end))
        return data[:end]

    def test_sign_new_document(self) -> None:
        document = self.__make_document()
        output = io.BytesIO()
        PDF.write(
            what=document,
            where_to=output,
            pkcs12_data=self.__pkcs12_data,
            password=b"test-password",
        )
        data = output.getvalue()
        signed = TestCase.get_assets_dir() / "test_sign_new_document.pdf"
        signed.write_bytes(data)
        reopened = TestCase.read(signed)
        assert reopened is not None
        self.assertEqual(reopened.get_title(), "Original title")
        self.assertEqual(reopened.get_number_of_pages(), 1)
        acroform = reopened["Trailer"]["Root"]["AcroForm"]
        self.assertEqual(acroform["SigFlags"], 3)
        self.assertEqual(len(acroform["Fields"]), 1)
        field = acroform["Fields"][0]
        self.assertIs(field, reopened.get_page(0)["Annots"][0])
        self.assertIs(field["P"], reopened.get_page(0))
        self.assertEqual(field["Rect"], [0, 0, 0, 0])
        self.assertEqual(field["T"], "Signature")
        self.assertEqual(field["FT"], "Sig")
        signature = field["V"]
        self.assertEqual(signature["Type"], "Sig")
        self.assertEqual(signature["Filter"], "Adobe.PPKLite")
        self.assertEqual(signature["SubFilter"], "adbe.pkcs7.detached")
        first, first_length, second, second_length = signature["ByteRange"]
        self.assertEqual(first, 0)
        self.assertEqual(second + second_length, len(data))
        self.assertEqual(
            data[first_length:second],
            b"<" + signature["Contents"].encode("ascii") + b">",
        )
        # Verify that both the signature and the issuer certificate are present.
        from cryptography.hazmat.primitives.serialization import pkcs7  # type: ignore[import-not-found]

        self.assertEqual(
            len(
                pkcs7.load_der_pkcs7_certificates(
                    self.__get_der_signature(signature["Contents"])
                )
            ),
            2,
        )

        # A normal full rewrite would invalidate this signature.
        unsigned_output = io.BytesIO()
        with self.assertRaises(NotImplementedError):
            PDF.write(
                what=reopened,
                where_to=unsigned_output,
                pkcs12_data=self.__pkcs12_data,
                password=b"test-password",
            )
        self.assertEqual(unsigned_output.getvalue(), b"")
        # No placeholder signature should remain in the original document.
        self.assertNotIn("AcroForm", document["Trailer"]["Root"])
        self.assertNotIn("Annots", document.get_page(0))

    def test_sign_existing_unsigned_document(self) -> None:
        document = self.__make_document()
        SingleColumnLayout(document.get_page(0)).append_layout_element(
            TextBox(field_name="name", value="Joris")
        )
        document.append_file("evidence.txt", b"evidence")
        path = (
            TestCase.get_assets_dir()
            / "test_sign_existing_unsigned_document_unsigned.pdf"
        )
        PDF.write(what=document, where_to=path)
        reopened_unsigned = TestCase.read(path)
        assert reopened_unsigned is not None
        document = reopened_unsigned
        signed_path = (
            TestCase.get_assets_dir()
            / "test_sign_existing_unsigned_document_signed.pdf"
        )
        PDF.write(
            what=document,
            where_to=signed_path,
            pkcs12_data=self.__pkcs12_data,
            password=b"test-password",
            field_name="Approval",
        )
        reopened = TestCase.read(signed_path)
        assert reopened is not None
        self.assertEqual(reopened.get_files(), {"evidence.txt": b"evidence"})
        self.assertEqual(
            [
                (f["T"], f["FT"])
                for f in reopened["Trailer"]["Root"]["AcroForm"]["Fields"]
            ],
            [("name", "Tx"), ("Approval", "Sig")],
        )
        self.assertEqual(
            reopened["Trailer"]["Root"]["AcroForm"]["Fields"][0]["V"], "Joris"
        )
        self.assertEqual(len(reopened.get_page(0)["Annots"]), 2)
        self.assertEqual(len(document["Trailer"]["Root"]["AcroForm"]["Fields"]), 1)
        self.assertEqual(len(document.get_page(0)["Annots"]), 1)

    def test_sign_invalid_credentials(self) -> None:
        document = self.__make_document()
        path = TestCase.get_assets_dir() / "test_sign_invalid_credentials.pdf"
        PDF.write(what=document, where_to=path)
        original = path.read_bytes()
        with self.assertRaises(ValueError):
            PDF.write(
                what=document,
                where_to=path,
                pkcs12_data=self.__pkcs12_data,
                password=b"wrong-password",
            )
        self.assertEqual(path.read_bytes(), original)
        self.assertNotIn("AcroForm", document["Trailer"]["Root"])
        self.assertNotIn("Annots", document.get_page(0))
        self.assertEqual(document.get("XRef"), [])
        # The document is still usable after a failed signing attempt.
        output = io.BytesIO()
        PDF.write(what=document, where_to=output)
        self.assertTrue(output.getvalue().startswith(b"%PDF-"))

    def test_sign_nonempty_buffer(self) -> None:
        output = io.BytesIO(b"existing")
        with self.assertRaises(ValueError):
            PDF.write(
                what=self.__make_document(),
                where_to=output,
                pkcs12_data=self.__pkcs12_data,
                password=b"test-password",
            )
        self.assertEqual(output.getvalue(), b"existing")

    @unittest.skipUnless(shutil.which("openssl"), "OpenSSL is needed to verify CMS.")
    def test_signature_verifies_and_detects_tampering(self) -> None:
        output = io.BytesIO()
        PDF.write(
            what=self.__make_document(),
            where_to=output,
            pkcs12_data=self.__pkcs12_data,
            password=b"test-password",
        )
        data = output.getvalue()
        path = TestCase.get_assets_dir()
        pdf = path / "test_signature_verifies_and_detects_tampering.pdf"
        pdf.write_bytes(data)
        document = TestCase.read(pdf)
        assert document is not None
        signature = document["Trailer"]["Root"]["AcroForm"]["Fields"][0]["V"]
        contents = signature["Contents"]
        assert isinstance(contents, hexstr)
        _, first_length, second, _ = signature["ByteRange"]
        (path / "test_signature_verifies_and_detects_tampering.der").write_bytes(
            self.__get_der_signature(contents)
        )
        (path / "test_signature_verifies_and_detects_tampering_ca.pem").write_bytes(
            self.__ca_pem
        )
        signed_content = data[:first_length] + data[second:]
        command = [
            "openssl",
            "cms",
            "-verify",
            "-binary",
            "-inform",
            "DER",
            "-in",
            str(path / "test_signature_verifies_and_detects_tampering.der"),
            "-content",
            str(path / "test_signature_verifies_and_detects_tampering_signed.bin"),
            "-CAfile",
            str(path / "test_signature_verifies_and_detects_tampering_ca.pem"),
            "-purpose",
            "any",
            "-out",
            str(path / "test_signature_verifies_and_detects_tampering_verified.bin"),
        ]
        (path / "test_signature_verifies_and_detects_tampering_signed.bin").write_bytes(
            signed_content
        )
        result = subprocess.run(command, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(
            (
                path / "test_signature_verifies_and_detects_tampering_verified.bin"
            ).read_bytes(),
            signed_content,
        )
        self.assertIn(b"Original title", signed_content)
        tampered = signed_content.replace(b"Original title", b"Modified title", 1)
        self.assertEqual(len(tampered), len(signed_content))
        tampered_path = (
            path / "test_signature_verifies_and_detects_tampering_tampered.bin"
        )
        tampered_path.write_bytes(tampered)
        command[command.index("-content") + 1] = str(tampered_path)
        command[command.index("-out") + 1] = str(
            path / "test_signature_verifies_and_detects_tampering_rejected.bin"
        )
        result = subprocess.run(command, capture_output=True)
        self.assertNotEqual(result.returncode, 0)

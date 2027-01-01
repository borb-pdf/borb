#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Insert a signature field before writing and sign the completed PDF."""

from __future__ import annotations

import datetime
import re
import typing

from borb.pdf.document import Document
from borb.pdf.primitives import hexstr, name, reference
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.visitor.node_visitor import NodeVisitor


class DigitalSignatureVisitor(WriteNewVisitor):
    """Wrap the normal write traversal in a single digital signature operation."""

    __BYTE_RANGE_PLACEHOLDER = [9999999999] * 4
    __CONTENTS_SIZE = 16384

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        pkcs12_data: bytes,
        root: NodeVisitor,
        field_name: str = "Signature",
        password: typing.Optional[bytes] = None,
    ) -> None:
        """Initialize the visitor using the PKCS#12 container and its password."""
        super().__init__(root=root)
        self.__pkcs12_data = pkcs12_data
        self.__password = password
        self.__field_name = field_name
        self.__has_been_used = False
        self.__signed_bytes: typing.Optional[bytes] = None

    #
    # PRIVATE
    #

    def __fill_signature(self, data: bytes, signature_offset: int) -> bytes:
        try:
            from cryptography.hazmat.primitives import hashes, serialization  # type: ignore[import-not-found]
            from cryptography.hazmat.primitives.serialization import pkcs12, pkcs7  # type: ignore[import-not-found]
        except ImportError as error:
            raise ImportError(
                "PDF signing requires cryptography (borb[encryption])."
            ) from error

        # IF the signature object is at the expected indirect-object offset
        # THEN locate only its placeholders, not matching bytes elsewhere.
        match = re.compile(
            rb"\d+ \d+ obj\n<</ByteRange "
            rb"(\[9999999999 9999999999 9999999999 9999999999\]) "
            rb"/Contents (<0{" + str(self.__CONTENTS_SIZE * 2).encode("ascii") + rb"}>)"
        ).match(data, signature_offset)
        if match is None:
            raise ValueError("The PDF signature placeholders were not serialized.")

        contents_start, contents_end = match.span(2)
        byte_range = (0, contents_start, contents_end, len(data) - contents_end)
        if any(value > 9999999999 for value in byte_range):
            raise ValueError("The PDF exceeds the reserved signature byte range.")

        # IF the byte range has been calculated
        # THEN write it before hashing, because it is itself signed data.
        byte_range_bytes = (
            "[" + " ".join(f"{value:010d}" for value in byte_range) + "]"
        ).encode("ascii")
        range_start, range_end = match.span(1)
        data = data[:range_start] + byte_range_bytes + data[range_end:]

        # Sign all bytes except the angle-bracketed /Contents value.
        private_key, certificate, additional_certificates = (
            pkcs12.load_key_and_certificates(self.__pkcs12_data, self.__password)
        )
        if private_key is None or certificate is None:
            raise ValueError(
                "The PKCS#12 container must contain a key and certificate."
            )
        builder = pkcs7.PKCS7SignatureBuilder().set_data(
            data[:contents_start] + data[contents_end:]
        )
        builder = builder.add_signer(certificate, private_key, hashes.SHA256())
        for additional_certificate in additional_certificates:
            builder = builder.add_certificate(additional_certificate)
        signature = builder.sign(
            serialization.Encoding.DER,
            [pkcs7.PKCS7Options.Binary, pkcs7.PKCS7Options.DetachedSignature],
        )
        if len(signature) > self.__CONTENTS_SIZE:
            raise ValueError("The CMS signature exceeds the reserved contents size.")

        # Replace precisely the reserved hexadecimal string, preserving offsets.
        contents = signature.hex().encode("ascii").ljust(self.__CONTENTS_SIZE * 2, b"0")
        return data[:contents_start] + b"<" + contents + b">" + data[contents_end:]

    #
    # PUBLIC
    #

    def bytes(self) -> bytes:
        """Return the signed output produced by this visitor."""
        if self.__signed_bytes is not None:
            return self.__signed_bytes
        return super().bytes()

    def visit(self, node: typing.Any) -> bool:
        """Insert a signature dictionary, delegate, then sign the serialized bytes."""
        if not isinstance(node, Document) or self.__has_been_used:
            return False
        self.__has_been_used = True

        if node._was_read_encrypted:
            raise NotImplementedError("Signing encrypted PDF input is not supported.")
        if node.get_number_of_pages() == 0:
            raise ValueError("The document must contain at least one page.")
        if not self.__field_name or "." in self.__field_name:
            raise ValueError(
                "The signature field name must be non-empty and contain no dots."
            )

        catalog = node["Trailer"]["Root"]
        page = node.get_page(0)
        acroform = catalog.get("AcroForm", {})
        if not isinstance(acroform, dict):
            raise ValueError("Invalid AcroForm dictionary.")
        if catalog.get("Perms"):
            raise NotImplementedError(
                "Signing a PDF with existing signatures is not supported."
            )

        # IF the document already has a signature
        # THEN reject it, because a full rewrite would invalidate it.
        fields = acroform.get("Fields", [])
        if not isinstance(fields, list):
            raise ValueError("Invalid AcroForm fields.")
        todo = list(fields)
        seen: typing.Set[int] = set()
        while todo:
            field = todo.pop()
            if isinstance(field, reference):
                field = field.get_referenced_object()
            if not isinstance(field, dict) or id(field) in seen:
                continue
            seen.add(id(field))
            value = field.get("V")
            if (field.get("FT") == "Sig" and value is not None) or (
                isinstance(value, dict)
                and (
                    value.get("Type") in ("Sig", "DocTimeStamp")
                    or ("ByteRange" in value and "Contents" in value)
                )
            ):
                raise NotImplementedError(
                    "Signing a PDF with existing signatures is not supported."
                )
            if field.get("T") == self.__field_name:
                raise ValueError(f"A field named {self.__field_name!r} already exists.")
            todo.extend(field.get("Kids", []))
        for ref in node.get("XRef", []):
            value = ref.get_referenced_object()
            if isinstance(value, dict) and (
                value.get("Type") in ("Sig", "DocTimeStamp")
                or ("ByteRange" in value and "Contents" in value)
            ):
                raise NotImplementedError(
                    "Signing a PDF with existing signatures is not supported."
                )

        # Insert a signature dictionary and invisible widget before building XRef.
        signature = {
            name("Type"): name("Sig"),
            name("Filter"): name("Adobe.PPKLite"),
            name("SubFilter"): name("adbe.pkcs7.detached"),
            name("M"): datetime.datetime.now(datetime.timezone.utc).strftime(
                "D:%Y%m%d%H%M%SZ"
            ),
            name("ByteRange"): list(self.__BYTE_RANGE_PLACEHOLDER),
            name("Contents"): hexstr("00" * self.__CONTENTS_SIZE),
        }
        widget = {
            name("Type"): name("Annot"),
            name("Subtype"): name("Widget"),
            name("FT"): name("Sig"),
            name("T"): self.__field_name,
            name("Rect"): [0, 0, 0, 0],
            name("F"): 132,
            name("P"): page,
            name("V"): signature,
        }
        original_acroform = catalog.get("AcroForm")
        original_annotations = page.get("Annots")
        if original_annotations is not None and not isinstance(
            original_annotations, list
        ):
            raise ValueError("Invalid page annotations.")

        catalog[name("AcroForm")] = {
            **acroform,
            name("Fields"): [*fields, widget],
            name("SigFlags"): int(acroform.get("SigFlags", 0)) | 3,
        }
        page[name("Annots")] = [*(original_annotations or []), widget]
        node["XRef"] = []

        try:
            # Let the existing visitors serialize everything, exactly once.
            if not self.go_to_root_and_visit(node):
                raise ValueError("The PDF could not be serialized.")

            # After serialization, use the signature object's actual XRef offset.
            signature_offset = next(
                (
                    ref.get_byte_offset()
                    for ref in node["XRef"]
                    if ref.get_referenced_object() is signature
                ),
                None,
            )
            if signature_offset is None:
                raise ValueError("The signature dictionary has no cross-reference.")
            self.__signed_bytes = self.__fill_signature(
                data=super().bytes(), signature_offset=signature_offset
            )
        finally:
            # The signature belongs only to the output, not the in-memory document.
            if original_acroform is None:
                catalog.pop("AcroForm", None)
            else:
                catalog[name("AcroForm")] = original_acroform
            if original_annotations is None:
                page.pop("Annots", None)
            else:
                page[name("Annots")] = original_annotations
            node["XRef"] = []

        return True

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Dispatch reads for complete PDF documents."""

from __future__ import annotations

import logging
import re
import typing

from borb.pdf.primitives import reference
from borb.pdf.visitor.read.security.security_handler import SecurityHandler
from borb.pdf.visitor.read.facade.facade_visitor import FacadeVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType, stream
    from borb.pdf.visitor.read.read_visitor import ReadVisitor


class DocumentLevelFacadeVisitor(FacadeVisitor):
    """Dispatch PDF reads and own the document's bytes, xref entries, and cache."""

    #
    # CONSTRUCTOR
    #

    def __init__(
        self, *, password: typing.Optional[typing.Union[str, bytes]] = None
    ) -> None:
        """Register the document read visitors and initialize parsing state."""
        super().__init__(root=None)
        self.__password = password
        self.__probing_trailer: bool = False
        self.__security_handler: typing.Optional[SecurityHandler] = None
        self.__encrypt_object_id: typing.Optional[typing.Tuple[int, int]] = None
        from borb.pdf.visitor.read.read_visitor import ReadVisitor
        from borb.pdf.visitor.read.document_visitor import DocumentVisitor
        from borb.pdf.visitor.read.plaintext_xref_visitor import PlaintextXRefVisitor
        from borb.pdf.visitor.read.dict_visitor import DictVisitor
        from borb.pdf.visitor.read.list_visitor import ListVisitor
        from borb.pdf.visitor.read.str_visitor import StrVisitor
        from borb.pdf.visitor.read.hex_str_visitor import HexStrVisitor
        from borb.pdf.visitor.read.obj_visitor import ObjVisitor
        from borb.pdf.visitor.read.name_visitor import NameVisitor
        from borb.pdf.visitor.read.float_visitor import FloatVisitor
        from borb.pdf.visitor.read.int_visitor import IntVisitor
        from borb.pdf.visitor.read.bool_visitor import BoolVisitor
        from borb.pdf.visitor.read.compressed_xref_visitor import CompressedXRefVisitor
        from borb.pdf.visitor.read.null_visitor import NullVisitor
        from borb.pdf.visitor.read.date_str_visitor import DateStrVisitor
        from borb.pdf.visitor.read.reference.byte_offset_reference_visitor import (
            ByteOffsetReferenceVisitor,
        )
        from borb.pdf.visitor.read.reference.obj_stm_reference_visitor import (
            ObjStmReferenceVisitor,
        )

        self.__visitors: typing.List[ReadVisitor] = [  # type: ignore[annotation-unchecked]
            DocumentVisitor(root=self),
            PlaintextXRefVisitor(root=self),
            CompressedXRefVisitor(root=self),
            ObjVisitor(root=self),
            # aggregation types
            DictVisitor(root=self),
            ListVisitor(root=self),
            # reference type
            ByteOffsetReferenceVisitor(root=self),
            ObjStmReferenceVisitor(root=self),
            # primitive types
            DateStrVisitor(root=self),
            StrVisitor(root=self),
            HexStrVisitor(root=self),
            NullVisitor(root=self),
            NameVisitor(root=self),
            BoolVisitor(root=self),
            FloatVisitor(root=self),
            IntVisitor(root=self),
        ]
        self.__source: bytes = b""  # type: ignore[annotation-unchecked]
        self.__references_being_resolved: typing.Set[int] = set()  # type: ignore[annotation-unchecked]
        self.__xref: typing.List[reference] = []  # type: ignore[annotation-unchecked]
        self.__cache: typing.Dict[int, typing.Any] = {}

    #
    # PRIVATE
    #

    @staticmethod
    def __get_stack_size(size: int = 2) -> int:
        """Return the current Python call stack depth for diagnostics."""
        import sys

        frame = sys._getframe(size)
        count: int = size
        while frame.f_back is not None:
            frame = frame.f_back
            count += 1
        return count

    #
    # PUBLIC
    #

    def append_to_xref(
        self, refs: typing.List[reference]
    ) -> DocumentLevelFacadeVisitor:
        """Append cross-reference entries in the order supplied and return this visitor."""
        self.__xref.extend(refs)
        return self

    def decrypt_stream(self, data: bytes, value: stream) -> bytes:
        """Return stream bytes with the crypt layer removed, if present."""
        handler = self.__security_handler
        # An unencrypted document has no crypt handler.
        if handler is None:
            return data

        # Only decrypt the active encrypted indirect object's data.
        if not self.is_decrypting_object():
            return data
        return handler.decrypt_stream(data=data, value=value)

    def decrypt_string(self, data: bytes) -> typing.Optional[bytes]:
        """Return plaintext bytes, or None when no string decryption applies."""
        handler = self.__security_handler
        # An unencrypted document has no crypt handler.
        if handler is None:
            return None

        # Leave strings alone when they are not in an encrypted object.
        if not self.is_decrypting_object():
            return None
        return handler.decrypt_string(data=data)

    def get_bytes(self) -> bytes:
        """Return the PDF bytes bound to this visitor."""
        return self.__source

    def get_child_by_class(self, cls: typing.Type) -> typing.Optional[ReadVisitor]:
        """Return the first registered child that is an instance of `cls`, or None."""
        for c in self.__visitors:
            if isinstance(c, cls):
                return c
        return None

    def get_document_bound_reference(
        self, ref: reference
    ) -> typing.Optional[reference]:
        """Return the last xref entry matching `ref` by object and generation number.

        Return None if no entry matches.
        """
        for xref_table_entry in self.__xref[::-1]:
            if (
                xref_table_entry.get_object_nr() == ref.get_object_nr()
                and xref_table_entry.get_generation_nr() == ref.get_generation_nr()
            ):
                return xref_table_entry
        return None

    def get_reference_is_being_resolved(self, ref: reference) -> bool:
        """Return whether this exact reference instance is marked as being resolved."""
        return id(ref) in self.__references_being_resolved

    def get_references_related_to_parent_object_stream(
        self, parent_object_stream_object_nr: int
    ) -> typing.List[reference]:
        """Return xref entries for objects stored in the given object stream.

        Return the entries in reverse registration order, or an empty list if none match.
        """
        refs: typing.List[reference] = []
        for xref_table_entry in self.__xref[::-1]:  # type: ignore[attr-defined]
            if (
                xref_table_entry.get_parent_stream_object_nr()
                == parent_object_stream_object_nr
            ):
                refs += [xref_table_entry]
        return refs

    def is_decrypting_object(self) -> bool:
        """Return whether a string token might still be ciphertext."""
        handler = self.__security_handler
        # No encryption dictionary was found in the document.
        if handler is None:
            return False

        # Do not decrypt objects that are not being read as indirect objects.
        if handler.object_nr is None:
            return False
        if handler.generation_nr is None:
            return False

        # The encryption dictionary itself is always plaintext.
        if (handler.object_nr, handler.generation_nr) == self.__encrypt_object_id:
            return False

        return True

    def is_encrypted(self) -> bool:
        """Return whether a password security handler is active."""
        return self.__security_handler is not None

    def is_probing_trailer(self) -> bool:
        """Return whether trailer references must remain unresolved."""
        return self.__probing_trailer

    def mark_reference_as_being_resolved(
        self, ref: reference
    ) -> DocumentLevelFacadeVisitor:
        """Mark this exact reference instance as being resolved and return this visitor."""
        self.__references_being_resolved.add(id(ref))
        return self

    def replace_xref_target(self, original: PDFType, replacement: PDFType) -> None:
        """Replace an indirect object without changing its reference number.

        Keep the cached parse result in sync so later reads see the same object.
        """
        for ref in self.__xref:
            if ref.get_referenced_object() is not original:
                continue
            ref._reference__referenced_object = replacement  # type: ignore[attr-defined]
            offset = ref.get_byte_offset()
            if offset is not None and offset in self.__cache:
                cached = self.__cache[offset]
                if cached[0] is original:
                    self.__cache[offset] = replacement, cached[1]

    def visit(
        self, node: typing.Union[bytes, PDFType]
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Dispatch a document read to the first child that returns a result.

        Pass source bytes for the initial read, or pass an offset or reference for
        dispatch within the bound document. Return the child's result or None.
        """
        if (
            isinstance(self, DocumentLevelFacadeVisitor)
            and isinstance(node, bytes)
            and self.__source == b""
        ):
            self.__source = node
            self.__cache = {}
            node = 0
        if (
            not self.__probing_trailer
            and isinstance(node, int)
            and node in self.__cache
        ):
            return self.__cache[node]
        for visitor in self.__visitors:
            # Do not dispatch back to this facade.
            if visitor is self:
                continue

            result = visitor.visit(node)
            if result is None:
                continue

            # During the initial trailer probe, references are not resolved
            # and objects may not yet be decrypted. Do not cache that result.
            if self.__probing_trailer:
                return result

            # Only results obtained from a byte offset can be cached.
            if not isinstance(node, int):
                return result
            if not isinstance(result, tuple):
                return result
            if len(result) != 2:
                return result
            if not isinstance(result[1], int):
                return result

            # The cache is reserved for objects spanning more than 256 bytes.
            if abs(result[1] - node) > 256:
                self.__cache[node] = result
            return result
        # debug
        if isinstance(node, int):
            logger = logging.getLogger(__name__)
            logger.debug(
                f"Unable to map byte-sequence starting at {node} to a PDF object."
            )
        # default case
        return None

    def visit_trailer(self, offset: int) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Authenticate before following the trailer's object references."""
        from borb.pdf.visitor.read.dict_visitor import DictVisitor

        visitor = self.get_child_by_class(DictVisitor)
        assert isinstance(visitor, DictVisitor)
        self.__probing_trailer = True
        try:
            result = visitor.visit(offset)
        finally:
            self.__probing_trailer = False
        # An unreadable trailer must be handled by the caller.
        if result is None:
            return result

        # Only a trailer dictionary can declare encryption.
        if not isinstance(result[0], dict):
            return result
        encryption = next(
            (
                value
                for key, value in result[0].items()
                if re.sub(
                    r"#([0-9A-Fa-f]{2})", lambda match: chr(int(match[1], 16)), key
                )
                == "Encrypt"
            ),
            None,
        )
        if encryption is not None:
            if isinstance(encryption, reference):
                # The encryption dictionary requires its own indirect object offset.
                if encryption.get_byte_offset() is None:
                    raise ValueError(
                        "The PDF encryption dictionary must be outside object streams."
                    )

                # The encryption dictionary cannot itself be stored in an object stream.
                if encryption.get_parent_stream_object_nr() is not None:
                    raise ValueError(
                        "The PDF encryption dictionary must be outside object streams."
                    )
                self.__encrypt_object_id = (
                    encryption.get_object_nr(),
                    encryption.get_generation_nr(),
                )
                resolved = self.visit(encryption)
                encryption = resolved[0] if resolved is not None else None
            if not isinstance(encryption, dict):
                raise ValueError("Invalid PDF encryption dictionary.")
            self.__security_handler = SecurityHandler.get_security_handler(
                encryption=encryption,
                file_ids=result[0].get("ID"),
                password=self.__password or b"",
            )
        self.__password = None
        return visitor.visit(offset)

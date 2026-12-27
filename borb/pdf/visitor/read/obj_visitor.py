#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read indirect PDF objects and streams."""

from __future__ import annotations

import typing

from borb.pdf.primitives import stream
from borb.pdf.visitor.read.read_visitor import ReadVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.visitor.read.facade.document_level_facade_visitor import (
        DocumentLevelFacadeVisitor,
    )
    from borb.pdf.visitor.read.security.security_handler import SecurityHandler
    from borb.pdf.primitives import PDFType


class ObjVisitor(ReadVisitor):
    """Read indirect PDF objects and streams."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    def __visit_object_body(
        self, offset: int, facade: DocumentLevelFacadeVisitor
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Read the object value and any following stream using the active object context."""
        # The dictionary and stream are read with the same object numbers.
        obj_or_dict_and_i = facade.visit(offset)
        assert obj_or_dict_and_i is not None
        obj_or_dict, i = obj_or_dict_and_i

        # read space
        while self.get_bytes()[i : i + 1] == b" ":
            i += 1

        # read newline (\n\r)
        if self.get_bytes()[i : i + 2] == b"\n\r":
            i += 2
        if self.get_bytes()[i : i + 2] == b"\r\n":
            i += 2
        if self.get_bytes()[i : i + 1] == b"\n":
            i += 1
        if self.get_bytes()[i : i + 1] == b"\r":
            i += 1

        # read 'endobj'
        has_seen_endobj: bool = False
        if self.get_bytes()[i : i + 6] == b"endobj":
            has_seen_endobj = True
            i += 6

        # read newline (\n\r)
        if self.get_bytes()[i : i + 2] == b"\n\r":
            i += 2
        if self.get_bytes()[i : i + 2] == b"\r\n":
            i += 2
        if self.get_bytes()[i : i + 1] == b"\n":
            i += 1
        if self.get_bytes()[i : i + 1] == b"\r":
            i += 1

        # IF we have read 'endobj'
        # THEN we do not need to read any further AND return
        if has_seen_endobj:
            return obj_or_dict, i

        # read 'stream'
        has_seen_stream: bool = False
        if self.get_bytes()[i : i + 6] == b"stream":
            has_seen_stream = True
            i += 6

        # read newline (\n\r)
        if self.get_bytes()[i : i + 2] == b"\n\r":
            i += 2
        if self.get_bytes()[i : i + 2] == b"\r\n":
            i += 2
        if self.get_bytes()[i : i + 1] == b"\n":
            i += 1
        if self.get_bytes()[i : i + 1] == b"\r":
            i += 1

        # read the bytes of the stream
        assert isinstance(obj_or_dict, dict)
        assert "Length" in obj_or_dict
        assert isinstance(obj_or_dict["Length"], int)
        length: int = obj_or_dict["Length"]
        stream_bytes: bytes = self.get_bytes()[i : i + length]
        i += length

        # read newline (\n\r)
        if self.get_bytes()[i : i + 2] == b"\n\r":
            i += 2
        if self.get_bytes()[i : i + 2] == b"\r\n":
            i += 2
        if self.get_bytes()[i : i + 1] == b"\n":
            i += 1
        if self.get_bytes()[i : i + 1] == b"\r":
            i += 1

        # read 'endstream'
        has_seen_endstream: bool = False
        if self.get_bytes()[i : i + 9] == b"endstream":
            has_seen_endstream = True
            i += 9

        # read newline (\n\r)
        if self.get_bytes()[i : i + 2] == b"\n\r":
            i += 2
        if self.get_bytes()[i : i + 2] == b"\r\n":
            i += 2
        if self.get_bytes()[i : i + 1] == b"\n":
            i += 1
        if self.get_bytes()[i : i + 1] == b"\r":
            i += 1

        # read 'endobj'
        if self.get_bytes()[i : i + 6] == b"endobj":
            i += 6

        # read newline (\n\r)
        if self.get_bytes()[i : i + 2] == b"\n\r":
            i += 2
        if self.get_bytes()[i : i + 2] == b"\r\n":
            i += 2
        if self.get_bytes()[i : i + 1] == b"\n":
            i += 1
        if self.get_bytes()[i : i + 1] == b"\r":
            i += 1

        # IF we have seen 'stream' and 'endstream' keyword
        # THEN we do not need to process any further bytes AND return
        if has_seen_stream and has_seen_endstream:
            retval = stream()
            # The input may be unfiltered; only keep filters declared in the PDF.
            retval.pop("Filter", None)
            for k, v in obj_or_dict.items():
                retval[k] = v
            # Remove encryption before any ordinary stream filter is applied.
            retval["Bytes"] = facade.decrypt_stream(data=stream_bytes, value=retval)
            retval["Length"] = len(retval["Bytes"])
            return retval, i

        # default
        return None

    #
    # PUBLIC
    #

    def visit(
        self, node: typing.Union[int, bytes]
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Read an indirect object or stream from a byte offset.

        Return the parsed value and next byte offset, or None if not recognized.
        """
        if not isinstance(node, int):
            return None
        if self.get_bytes()[node] not in b"0123456789":
            return None

        # read object nr
        i: int = node
        j: int = node
        while self.get_bytes()[j] in b"0123456789":
            j += 1
        object_nr: int = int(self.get_bytes()[i:j].decode())

        # read space
        i = j
        if self.get_bytes()[i : i + 1] != b" ":
            return None
        while self.get_bytes()[j : j + 1] == b" ":
            j += 1

        # read generation number
        i = j
        if self.get_bytes()[i] not in b"0123456789":
            return None
        while self.get_bytes()[j] in b"0123456789":
            j += 1
        generation_nr: int = int(self.get_bytes()[i:j].decode())

        # read space
        i = j
        if self.get_bytes()[i : i + 1] != b" ":
            return None
        while self.get_bytes()[j : j + 1] == b" ":
            j += 1

        # read 'obj'
        i = j
        if self.get_bytes()[i : i + 3] != b"obj":
            return None
        i += 3

        # read newline or SPACE (\n\r )
        if self.get_bytes()[i : i + 2] == b"\n\n":
            i += 2
        if self.get_bytes()[i : i + 2] == b"\n\r":
            i += 2
        if self.get_bytes()[i : i + 2] == b"\r\n":
            i += 2
        if self.get_bytes()[i : i + 1] == b"\n":
            i += 1
        if self.get_bytes()[i : i + 1] == b"\r":
            i += 1
        if self.get_bytes()[i : i + 1] == b" ":
            i += 1

        from borb.pdf.visitor.read.facade.document_level_facade_visitor import (
            DocumentLevelFacadeVisitor,
        )

        facade = self.get_root()
        assert isinstance(facade, DocumentLevelFacadeVisitor)
        handler: typing.Optional[SecurityHandler] = (
            facade._DocumentLevelFacadeVisitor__security_handler  # type: ignore[attr-defined]
        )
        # Plain PDFs do not need an encryption context.
        if handler is None:
            return self.__visit_object_body(offset=i, facade=facade)

        # A referenced object can be read before this object's body is finished.
        previous_object_nr = handler.object_nr
        previous_generation_nr = handler.generation_nr
        handler.object_nr = object_nr
        handler.generation_nr = generation_nr
        try:
            return self.__visit_object_body(offset=i, facade=facade)
        finally:
            handler.object_nr = previous_object_nr
            handler.generation_nr = previous_generation_nr

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Share a write facade's output buffer and reference lookup."""

from __future__ import annotations

import typing

from borb.pdf.visitor.node_visitor import NodeVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class WriteNewVisitor(NodeVisitor):
    """Share a write facade's output buffer and reference lookup."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, root: typing.Optional[NodeVisitor] = None) -> None:
        """Initialize a `WriteNewVisitor` instance.

        This constructor sets up the base functionality for the `WriteNewVisitor` class,
        which is designed to traverse and write or persist the structure of a PDF document.

        :param root: The root visitor node of the document's structure. It can be a `NodeVisitor`
                        object representing the starting point of the document traversal or `None`
                        if the root node is not provided. Defaults to `None`.
        """
        super().__init__()
        self.__root: typing.Optional[NodeVisitor] = root

    #
    # PRIVATE
    #

    def _append_bytes_or_str(
        self, bytes_or_str: typing.Union[bytes, str]
    ) -> WriteNewVisitor:
        """Append raw bytes or a Latin-1 encoded string to the output."""
        # IF the root is None
        # THEN return
        root: typing.Optional[NodeVisitor] = self.__root
        if root is None:
            return self

        # IF the root is not a DocumentLevelFacadeVisitor
        # THEN return
        from borb.pdf.visitor.write_new.document_level_facade_visitor import (
            DocumentLevelFacadeVisitor,
        )

        if not isinstance(root, DocumentLevelFacadeVisitor):
            return self

        # IF we are dealing with str
        # THEN convert to bytes
        bts = b""
        if isinstance(bytes_or_str, bytes):
            bts = bytes_or_str
        if isinstance(bytes_or_str, str):
            bts = bytes_or_str.encode("latin1")

        # append
        root._append_bytes(bts)

        # return
        return self

    def _append_newline_to_output_stream(self) -> WriteNewVisitor:
        """Append a newline when the existing output requires one."""
        # IF the root is None
        # THEN return
        root: typing.Optional[NodeVisitor] = self.__root
        if root is None:
            return self

        # IF the root is not a DocumentLevelFacadeVisitor
        # THEN return
        from borb.pdf.visitor.write_new.document_level_facade_visitor import (
            DocumentLevelFacadeVisitor,
        )

        if not isinstance(root, DocumentLevelFacadeVisitor):
            return self

        # IF we have not yet persisted any bytes
        # THEN the space is not needed
        if len(root.bytes()) == 0:
            return self

        # IF the last character persisted was a newline
        # THEN newline is not needed
        if root.bytes()[-1] == b"\n"[0]:
            return self

        root._append_bytes(b"\n")
        return self

    def _append_space_to_output_stream(self) -> WriteNewVisitor:
        """Append a space when the existing output requires one."""
        # IF the root is None
        # THEN return
        root: typing.Optional[NodeVisitor] = self.__root
        if root is None:
            return self

        # IF the root is not a DocumentLevelFacadeVisitor
        # THEN return
        from borb.pdf.visitor.write_new.document_level_facade_visitor import (
            DocumentLevelFacadeVisitor,
        )

        if not isinstance(root, DocumentLevelFacadeVisitor):
            return self

        # IF we have not yet persisted any bytes
        # THEN the space is not needed
        if len(root.bytes()) == 0:
            return self

        # IF the last character persisted was a newline
        # THEN newline is not needed
        if root.bytes()[-1] == b" "[0]:
            return self

        root._append_bytes(b" ")
        return self

    #
    # PUBLIC
    #

    def bytes(self) -> bytes:
        """Return the write facade's buffered bytes, or empty bytes without a facade."""
        r: typing.Optional[NodeVisitor] = self.__root
        from borb.pdf.visitor.write_new.document_level_facade_visitor import (
            DocumentLevelFacadeVisitor,
        )

        if r is not None and isinstance(r, DocumentLevelFacadeVisitor):
            return r.bytes()
        return b""

    def go_to_root_and_get_reference(self, node: typing.Any) -> PDFType:
        """Look up the node's indirect reference, falling back to the original node."""
        if self.__root is None:
            return node
        try:
            return self.__root.get_reference(node)  # type: ignore[attr-defined]
        except:
            pass
        return node

    def go_to_root_and_visit(self, node: typing.Any) -> typing.Optional[typing.Any]:
        """Forward the node to the write root or return False if there is no root."""
        if self.__root is None:
            return False
        return self.__root.visit(node=node)

    def tell(self) -> int:
        """Return the output offset in bytes, or -1 without a write facade."""
        r: typing.Optional[NodeVisitor] = self.__root
        from borb.pdf.visitor.write_new.document_level_facade_visitor import (
            DocumentLevelFacadeVisitor,
        )

        if r is not None and isinstance(r, DocumentLevelFacadeVisitor):
            return r.tell()
        return -1

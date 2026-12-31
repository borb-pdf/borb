#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write a literal PDF string or name into the output buffer."""

import re
import typing

from borb.pdf.primitives import hexstr, name
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor


class StrVisitor(WriteNewVisitor):
    """Write a literal PDF string or name into the output buffer."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __encode_literal(value: str) -> bytes:
        # The reader returns uninterpreted byte strings as Latin-1 text.
        # Preserve those bytes; use UTF-16BE with a BOM when Unicode requires it.
        try:
            data = value.encode("latin-1")
        except UnicodeEncodeError:
            data = b"\xfe\xff" + value.encode("utf-16-be")

        # Escape PDF literal string delimiters and control bytes.
        escapes = {
            0x08: b"\\b",
            0x09: b"\\t",
            0x0A: b"\\n",
            0x0C: b"\\f",
            0x0D: b"\\r",
            0x28: b"\\(",
            0x29: b"\\)",
            0x5C: b"\\\\",
        }

        def escape_byte(match: re.Match[bytes]) -> bytes:
            byte = match.group(0)[0]
            return escapes[byte] if byte in escapes else f"\\{byte:03o}".encode("ascii")

        return b"(" + re.sub(rb"[\x00-\x1f\x7f-\xff()\\]", escape_byte, data) + b")"

    #
    # PUBLIC
    #

    def visit(self, node: typing.Any) -> bool:
        """Write a literal PDF string or name into the output buffer.

        Return True if the visitor handled the node; otherwise, return False.
        """
        if isinstance(node, hexstr):
            return False
        if not isinstance(node, str):
            return False

        # name
        if isinstance(node, name):
            self._append_bytes_or_str(f"/{node}")
            return True

        # default
        self._append_bytes_or_str(StrVisitor.__encode_literal(node))
        return True

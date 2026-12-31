#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write a PDF dictionary to the output buffer."""

from __future__ import annotations

import typing

from borb.pdf.primitives import hexstr, name, reference, stream
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class DictVisitor(WriteNewVisitor):
    """Write a PDF dictionary to the output buffer."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __encode_embedded_files(tree: dict) -> typing.Optional[dict]:
        # Encode and sort name-tree keys by their actual PDF bytes, not by
        # Python's Unicode ordering. Write a flat tree without altering the input.
        todo: typing.List[typing.Any] = [tree]
        seen: typing.Set[int] = set()
        entries: typing.List[typing.Tuple[hexstr, PDFType]] = []
        while todo:
            node = todo.pop()
            if isinstance(node, reference):
                node = node.get_referenced_object()
            if not isinstance(node, dict) or id(node) in seen:
                return None
            seen.add(id(node))
            kids = node.get("Kids", [])
            if not isinstance(kids, list):
                return None
            todo.extend(kids)
            pairs = node.get("Names", [])
            if not isinstance(pairs, list) or len(pairs) % 2:
                return None
            for key, specification in zip(pairs[::2], pairs[1::2]):
                if not isinstance(key, str) or isinstance(key, name):
                    return None
                entries.append((DictVisitor.__encode_text_string(key), specification))

        pairs = []
        for key, specification in sorted(
            entries, key=lambda entry: entry[0].to_bytes()
        ):
            pairs.extend([key, specification])
        retval = dict(tree)
        retval.pop("Kids", None)
        retval.pop("Limits", None)
        retval[name("Names")] = pairs
        return retval

    @staticmethod
    def __encode_text_string(value: str) -> hexstr:
        from borb.pdf.font.common_font_encondings import CommonFontEncodings

        if isinstance(value, hexstr):
            return value
        mapping = CommonFontEncodings.PDF_DOC_ENCODING_UNICODE_TO_CHARACTER_CODE
        try:
            data = bytes(mapping[c] for c in value)
            if data.startswith((b"\xfe\xff", b"\xff\xfe", b"\xef\xbb\xbf")):
                data = b"\xfe\xff" + value.encode("utf-16-be")
        except KeyError:
            data = b"\xfe\xff" + value.encode("utf-16-be")
        return hexstr(data.hex())

    #
    # PUBLIC
    #

    def visit(self, node: typing.Any) -> bool:
        """Write a PDF dictionary to the output buffer.

        Return True if the visitor handled the node; otherwise, return False.
        """
        # check whether we have a dict
        if not isinstance(node, dict):
            return False
        if isinstance(node, stream):
            return False

        # start dictionary
        self._append_bytes_or_str("<<")

        # write_new pairs
        for i, k in enumerate(sorted(node.keys())):

            # write_new key
            assert isinstance(k, str)
            if i == 0:
                self._append_bytes_or_str(f"/{k}")
                self._append_space_to_output_stream()
            else:
                self._append_space_to_output_stream()
                self._append_bytes_or_str(f"/{k}")
                self._append_space_to_output_stream()

            # IF this is the embedded file name tree
            # THEN write its encoded keys in PDF byte order
            value = node[k]
            if k == "EmbeddedFiles" and isinstance(value, dict):
                encoded_tree = DictVisitor.__encode_embedded_files(value)
                if encoded_tree is not None:
                    self.go_to_root_and_visit(encoded_tree)
                    continue

            # IF this is a file specification with an embedded file
            # THEN encode its Unicode filename and description as text
            if isinstance(node.get("EF"), dict):
                if k in ("UF", "Desc") and type(value) is str:
                    self.go_to_root_and_visit(DictVisitor.__encode_text_string(value))
                    continue
                # The legacy /F filename is not a Unicode text string.
                # When it is the same as /UF, write an ASCII fallback.
                if k == "F" and type(value) is str and value == node.get("UF"):
                    self.go_to_root_and_visit(
                        hexstr(value.encode("ascii", "replace").hex())
                    )
                    continue

            # write_new value
            v: PDFType = self.go_to_root_and_get_reference(value)
            self.go_to_root_and_visit(v)

        # end dictionary
        self._append_bytes_or_str(">>")

        # return
        return True

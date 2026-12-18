#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build a Document from source bytes and a parsed trailer."""

import typing

from borb.pdf.primitives import PDFType
from borb.pdf.visitor.read.pdf_bytes import PDFBytes
from borb.pdf.visitor.read.read_visitor import ReadVisitor


class DocumentVisitor(ReadVisitor):
    """Build a Document from source bytes and a parsed trailer."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def visit(
        self, node: typing.Union[int, bytes]
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Read a document, including its cross-references and trailer.

        Only byte offset zero is handled. Return the document and the byte length,
        or None when the input is not recognized.
        """
        if not isinstance(node, int):
            return None
        if node != 0:
            return None

        # read first bytes
        # fmt: off
        pdf_start_byte_pos: int = PDFBytes.next_start_of_pdf_keyword(pdf_bytes=self.get_bytes(), start=0)

        # IF we can not find '%PDF-' in the file
        # THEN return None
        if pdf_start_byte_pos == -1:
            return None

        # IF the first bytes of the file do not start with '%PDF-'
        # THEN (left) trim the source until it starts as such
        if pdf_start_byte_pos != 0:
            self.get_root()._DocumentLevelFacadeVisitor__source = self.get_root()._DocumentLevelFacadeVisitor__source[pdf_start_byte_pos:]    # type: ignore[attr-defined]
        # fmt: on

        # go to end of file to find 'EOF'
        # fmt: off
        index_of_eof: int = PDFBytes.previous_eof_keyword(pdf_bytes=self.get_bytes(), start=len(self.get_bytes()))
        if index_of_eof == -1:
            return None
        # fmt: on

        # read number above %%EOF
        # fmt: off
        i: int = index_of_eof
        if self.get_bytes()[i-2:i] == b'\n\r':
            i -= 2
        if self.get_bytes()[i-2:i] == b'\r\n':
            i -= 2
        if self.get_bytes()[i-1:i] == b'\n':
            i -= 1
        if self.get_bytes()[i-1:i] == b'\r':
            i -= 1
        j: int = i - 1
        while self.get_bytes()[j:j+1] in b'0123456789':
            j -= 1
        j += 1
        start_of_xref: int = int(self.get_bytes()[j:i].decode().strip())
        # fmt: on

        # process (first) xref
        xref_and_j = self.go_to_root_visitor_and_visit(start_of_xref)
        assert xref_and_j is not None
        xref, j = xref_and_j

        # IF the first bytes after start_of_xref are not 'xref'
        # THEN we have processed a stream (compressed) xref
        # AND we can expect the trailer dictionary somewhere else
        if self.get_bytes()[start_of_xref : start_of_xref + 4] != b"xref":
            start_of_trailer_dict_pos = PDFBytes.next_start_of_dictionary(
                pdf_bytes=self.get_bytes(), start=start_of_xref
            )

            # avoid using root_generic_visit
            # as this would only trigger another compressed_xref_visitor
            from borb.pdf.visitor.read.dict_visitor import DictVisitor

            dict_visitor: DictVisitor = self.get_root().get_child_by_class(DictVisitor)  # type: ignore[attr-defined]
            trailer_dictionary_and_j = dict_visitor.visit(start_of_trailer_dict_pos)
        else:
            start_of_trailer_dict_pos = PDFBytes.next_start_of_dictionary(
                pdf_bytes=self.get_bytes(), start=j
            )
            trailer_dictionary_and_j = self.go_to_root_visitor_and_visit(
                start_of_trailer_dict_pos
            )

        # process trailer dictionary
        # fmt: off
        assert trailer_dictionary_and_j is not None
        trailer_dictionary, j = trailer_dictionary_and_j
        assert isinstance(trailer_dictionary, dict)
        # fmt: on

        # populate a (proper) Document
        from borb.pdf.document import Document

        retval: Document = Document()
        retval["XRef"] = self.get_root()._DocumentLevelFacadeVisitor__xref  # type: ignore[attr-defined]
        retval["Trailer"] = trailer_dictionary

        # handle recursive references
        from borb.pdf.visitor.read.reference_visitor.deferred_reference_visitor import (
            DeferredReferenceVisitor,
        )

        retval = DeferredReferenceVisitor(self._ReadVisitor__parent).visit(retval)  # type: ignore[assignment, attr-defined]
        assert isinstance(retval, Document)

        # (back)link Page(s) to Document
        for i in range(0, retval.get_number_of_pages()):
            try:
                retval.get_page(i)._Page__document = retval  # type: ignore[attr-defined]
            except:
                pass

        # return
        return retval, len(self.get_bytes())

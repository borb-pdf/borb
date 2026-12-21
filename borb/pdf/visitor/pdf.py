#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read and write PDF documents."""

import io
import pathlib
import typing

from borb.pdf.document import Document


class PDF:
    """Provide entry points for reading and writing PDF documents."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    @staticmethod
    def read(
        where_from: typing.Union[str, pathlib.Path],
        *,
        password: typing.Optional[typing.Union[str, bytes]] = None,
    ) -> typing.Optional[Document]:
        """Read a PDF file into a Document.

        :param where_from: Path to an existing PDF file.
        :param password: User or owner password for an encrypted PDF.
            Encrypted input requires the borb[encryption] extra.
        :raises ValueError: If the password is missing or incorrect.
        :raises ImportError: If encrypted input requires the missing extra.
        :raises NotImplementedError: If the PDF uses an unsupported security handler.
        :return: The parsed document, or None if the visitor produces no result.
            File access and parsing errors can propagate.
        """
        if isinstance(where_from, str):
            where_from = pathlib.Path(where_from)
        assert isinstance(where_from, pathlib.Path), "'where_from' must be a file path."
        assert where_from.exists(), f"PDF file does not exist: {where_from}."

        # read all bytes
        bts: bytes = b""
        with open(where_from, "rb") as pdf_file_handle:
            bts = pdf_file_handle.read()

        # instantiate DocumentLevelFacadeVisitor
        from borb.pdf.visitor.read.facade.document_level_facade_visitor import (
            DocumentLevelFacadeVisitor,
        )

        rv = DocumentLevelFacadeVisitor(password=password)
        document_and_index = rv.visit(bts)
        if document_and_index is None:
            return None
        assert isinstance(document_and_index[0], Document)

        # UsageStatistics
        try:
            from borb.pdf import UsageStatistics

            UsageStatistics.event(
                what="PDF.read",
                number_of_documents=1,
                number_of_pages=document_and_index[0].get_number_of_pages(),
            )
        except:
            pass

        # return
        return document_and_index[0]

    @staticmethod
    def write(
        what: Document,
        where_to: typing.Union[pathlib.Path, str, typing.BinaryIO],
        subset_fonts: bool = False,
    ) -> None:
        """Serialize a document and write the resulting PDF bytes.

        A path destination is overwritten and missing parent directories are
        created. An io.BytesIO destination is written at its current position.

        :param what: Document to serialize.
        :param where_to: File path or io.BytesIO buffer.
        :raises NotImplementedError: If the document was read from encrypted input.
        """
        # Do not silently drop password protection when saving.
        if what._was_read_encrypted:
            raise NotImplementedError(
                "Writing a document read from an encrypted PDF is not supported."
            )

        # instantiate DocumentLevelFacadeVisitor
        from borb.pdf.visitor.write_new.document_level_facade_visitor import (
            DocumentLevelFacadeVisitor,
        )

        rv: DocumentLevelFacadeVisitor = DocumentLevelFacadeVisitor(
            subset_fonts=subset_fonts
        )

        # convert everything to bytes using visitor design pattern
        rv.visit(node=what)

        # UsageStatistics
        try:
            from borb.pdf import UsageStatistics

            UsageStatistics.event(
                what="PDF.write",
                number_of_documents=1,
                number_of_pages=what.get_number_of_pages(),
            )
        except:
            pass

        # handle typing.BinaryIO
        if isinstance(where_to, io.BytesIO):
            where_to.write(rv.bytes())

        # handle pathlib.path
        if isinstance(where_to, pathlib.Path):
            if not where_to.parent.exists():
                where_to.parent.mkdir(parents=True)
            assert where_to.parent.exists()
            with open(where_to, "wb") as pdf_file_handle:
                pdf_file_handle.write(rv.bytes())

        # handle str
        if isinstance(where_to, str):
            where_to = pathlib.Path(where_to)
            if not where_to.parent.exists():
                where_to.parent.mkdir(parents=True)
            assert where_to.parent.exists()
            with open(where_to, "wb") as pdf_file_handle:
                pdf_file_handle.write(rv.bytes())

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Locate byte patterns used when parsing PDF files."""

import typing


class PDFBytes:
    """Locate delimiters, digits, and markers in PDF bytes."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __find_next(
        look_for_bytes: typing.List[bytes],
        look_in_bytes: bytes,
        start: typing.Optional[int] = None,
        end: typing.Optional[int] = None,
    ) -> int:
        start = start or 0
        end = end or (start + 1024)
        assert start >= 0
        assert end >= 0
        assert end > start
        if len(look_for_bytes) == 1:
            return look_in_bytes.find(
                look_for_bytes[0], start, min(end, len(look_in_bytes))
            )
        else:
            look_for_bytes_sorted: typing.List[bytes] = sorted(
                look_for_bytes, key=lambda x: len(x), reverse=True
            )
            earliest: typing.Optional[int] = None
            for lfb in look_for_bytes_sorted:
                i: int = look_in_bytes.find(lfb, start, min(end, len(look_in_bytes)))
                if i == -1:
                    continue
                if earliest is None or i < earliest:
                    earliest = i
            return earliest or -1

    @staticmethod
    def __find_previous(
        look_for_bytes: typing.List[bytes],
        look_in_bytes: bytes,
        start: typing.Optional[int] = None,
        end: typing.Optional[int] = None,
    ) -> int:
        start = start or 0
        end = max(0, end or (start - 1024))
        assert start >= 0
        assert end >= 0
        assert end < start
        if len(look_for_bytes) == 1:
            return look_in_bytes.rfind(
                look_for_bytes[0], end, min(start, len(look_in_bytes))
            )
        else:
            look_for_bytes_sorted: typing.List[bytes] = sorted(
                look_for_bytes, key=lambda x: len(x), reverse=True
            )
            latest: typing.Optional[int] = None
            for lfb in look_for_bytes_sorted:
                i: int = look_in_bytes.rfind(lfb, 0, end)
                if i == -1:
                    continue
                if latest is None or i > latest:
                    latest = i
            return latest or -1

    #
    # PUBLIC
    #

    @staticmethod
    def next_integer(
        pdf_bytes: bytes,
        start: typing.Optional[int] = None,
        end: typing.Optional[int] = None,
    ):
        """Find the next ASCII digit.

        :param pdf_bytes: Bytes to search.
        :param start: Inclusive lower bound; defaults to zero.
        :param end: Exclusive upper bound; defaults to 1024 bytes after start.
        :return: Zero-based byte offset of the match, or -1.
        """
        start = start or 0
        end = end or (start + 1024)
        i: int = start
        while i < min(end, len(pdf_bytes)) and pdf_bytes[i] not in [
            x[0] for x in [b"0", b"1", b"2", b"3", b"4", b"5", b"6", b"7", b"8", b"9"]
        ]:
            i += 1
        if i < min(end, len(pdf_bytes)) and pdf_bytes[i] in [
            x[0] for x in [b"0", b"1", b"2", b"3", b"4", b"5", b"6", b"7", b"8", b"9"]
        ]:
            return i
        return -1

    @staticmethod
    def next_newline(
        pdf_bytes: bytes,
        start: typing.Optional[int] = None,
        end: typing.Optional[int] = None,
    ):
        """Find the next carriage return or line feed.

        :param pdf_bytes: Bytes to search.
        :param start: Inclusive lower bound; defaults to zero.
        :param end: Exclusive upper bound; defaults to 1024 bytes after start.
        :return: Zero-based byte offset of the match, or -1.
        """
        return PDFBytes.__find_next(
            look_for_bytes=[b"\n", b"\n\r", b"\r\n", b"\r"],
            look_in_bytes=pdf_bytes,
            start=start,
            end=end,
        )

    @staticmethod
    def next_space(
        pdf_bytes: bytes,
        start: typing.Optional[int] = None,
        end: typing.Optional[int] = None,
    ) -> int:
        """Find the next ASCII space.

        :param pdf_bytes: Bytes to search.
        :param start: Inclusive lower bound; defaults to zero.
        :param end: Exclusive upper bound; defaults to 1024 bytes after start.
        :return: Zero-based byte offset of the match, or -1.
        """
        return PDFBytes.__find_next(
            look_for_bytes=[b" "], look_in_bytes=pdf_bytes, start=start, end=end
        )

    @staticmethod
    def next_start_of_dictionary(
        pdf_bytes: bytes,
        start: typing.Optional[int] = None,
        end: typing.Optional[int] = None,
    ) -> int:
        """Find the next << byte sequence.

        :param pdf_bytes: Bytes to search.
        :param start: Inclusive lower bound; defaults to zero.
        :param end: Exclusive upper bound; defaults to 1024 bytes after start.
        :return: Zero-based byte offset of the match, or -1.
        """
        return PDFBytes.__find_next(
            look_for_bytes=[b"<<"], look_in_bytes=pdf_bytes, start=start, end=end
        )

    @staticmethod
    def next_start_of_pdf_keyword(
        pdf_bytes: bytes,
        start: typing.Optional[int] = None,
        end: typing.Optional[int] = None,
    ) -> int:
        """Find the next %PDF byte sequence.

        :param pdf_bytes: Bytes to search.
        :param start: Inclusive lower bound; defaults to zero.
        :param end: Exclusive upper bound; defaults to 1024 bytes after start.
        :return: Zero-based byte offset of the match, or -1.
        """
        return PDFBytes.__find_next(
            look_for_bytes=[b"%PDF"], look_in_bytes=pdf_bytes, start=start, end=end
        )

    @staticmethod
    def previous_eof_keyword(
        pdf_bytes: bytes,
        start: typing.Optional[int] = None,
        end: typing.Optional[int] = None,
    ) -> int:
        """Find the last %%EOF marker before a given offset.

        :param pdf_bytes: Bytes to search.
        :param start: Positive, exclusive upper bound for the backward search.
        :param end: Inclusive lower bound; defaults to at most 1024 bytes back.
        :return: Zero-based byte offset of the match, or -1.
        """
        return PDFBytes.__find_previous(
            look_for_bytes=[b"%%EOF"], look_in_bytes=pdf_bytes, start=start, end=end
        )

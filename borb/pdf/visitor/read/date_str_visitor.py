#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read PDF date strings."""

from __future__ import annotations

import typing

from borb.pdf.primitives import datestr
from borb.pdf.visitor.read.read_visitor import ReadVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class DateStrVisitor(ReadVisitor):
    """Read PDF date strings."""

    __STR_CLOSE_BRACKET = b")"
    __STR_OPEN_BRACKET = b"("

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
        self, node: typing.Union[int, PDFType]
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Read a date string from a byte offset.

        Return the parsed value and next byte offset, or None if not recognized.
        """
        if not isinstance(node, int):
            return None
        if self.get_bytes()[node : node + 1] != DateStrVisitor.__STR_OPEN_BRACKET:
            return None

        from borb.pdf.visitor.read.facade.document_level_facade_visitor import (
            DocumentLevelFacadeVisitor,
        )

        facade = self.get_parent()
        if (
            isinstance(facade, DocumentLevelFacadeVisitor)
            and facade.is_decrypting_object()
        ):
            # Ciphertext is not a date. Let the literal visitor decode it first.
            return None

        # "D:20250427010437+00'00'"

        # D:
        i: int = node
        j: int = i + 1
        if (
            self.get_bytes()[j : j + 1] == b"D"
            and (j + 1) < len(self.get_bytes())
            and self.get_bytes()[j + 1 : j + 2] == b":"
        ):
            j += 2

        # <yyyy><mm><dd><hh><mm><ss>
        year: typing.Optional[int] = None
        if (
            self.get_bytes()[j : j + 1] in b"0123456789"
            and (j + 1) < len(self.get_bytes())
            and self.get_bytes()[j + 1 : j + 2] in b"0123456789"
            and (j + 2) < len(self.get_bytes())
            and self.get_bytes()[j + 2 : j + 3] in b"0123456789"
            and (j + 3) < len(self.get_bytes())
            and self.get_bytes()[j + 3 : j + 4] in b"0123456789"
        ):
            year = int(self.get_bytes()[j : j + 4].decode("latin1"))
            j += 4

        month: typing.Optional[int] = None
        if (
            self.get_bytes()[j : j + 1] in b"0123456789"
            and (j + 1) < len(self.get_bytes())
            and self.get_bytes()[j + 1 : j + 2] in b"0123456789"
        ):
            month = int(self.get_bytes()[j : j + 2].decode("latin1"))
            j += 2
        if month is None or month < 1 or month > 12:
            return None

        day: typing.Optional[int] = None
        if (
            self.get_bytes()[j : j + 1] in b"0123456789"
            and (j + 1) < len(self.get_bytes())
            and self.get_bytes()[j + 1 : j + 2] in b"0123456789"
        ):
            day = int(self.get_bytes()[j : j + 2].decode("latin1"))
            j += 2
        if day is None or day < 1 or day > 31:
            return None

        hour: typing.Optional[int] = None
        if (
            self.get_bytes()[j : j + 1] in b"0123456789"
            and (j + 1) < len(self.get_bytes())
            and self.get_bytes()[j + 1 : j + 2] in b"0123456789"
        ):
            hour = int(self.get_bytes()[j : j + 2].decode("latin1"))
            j += 2
        if hour is None or hour < 1 or hour > 24:
            return None

        minute: typing.Optional[int] = None
        if (
            self.get_bytes()[j : j + 1] in b"0123456789"
            and (j + 1) < len(self.get_bytes())
            and self.get_bytes()[j + 1 : j + 2] in b"0123456789"
        ):
            minute = int(self.get_bytes()[j : j + 2].decode("latin1"))
            j += 2
        if minute is None or minute > 59:
            return None

        second: typing.Optional[int] = None
        if (
            self.get_bytes()[j : j + 1] in b"0123456789"
            and (j + 1) < len(self.get_bytes())
            and self.get_bytes()[j + 1 : j + 2] in b"0123456789"
        ):
            second = int(self.get_bytes()[j : j + 2].decode("latin1"))
            j += 2
        if second is None or second > 59:
            return None

        if self.get_bytes()[j : j + 1] == DateStrVisitor.__STR_CLOSE_BRACKET:
            return datestr(self.get_bytes()[i:j]), j + 1

        if self.get_bytes()[j : j + 1] in b"+-":
            j += 1

        hour_timezone: typing.Optional[int] = None
        if (
            self.get_bytes()[j : j + 1] in b"0123456789"
            and (j + 1) < len(self.get_bytes())
            and self.get_bytes()[j + 1 : j + 2] in b"0123456789"
        ):
            hour_timezone = int(self.get_bytes()[j : j + 2].decode("latin1"))
            j += 2
        if hour_timezone is None or hour_timezone > 59:
            return None

        if self.get_bytes()[j : j + 1] in b"'":
            j += 1
        else:
            return None

        second_timezone: typing.Optional[int] = None
        if (
            self.get_bytes()[j : j + 1] in b"0123456789"
            and (j + 1) < len(self.get_bytes())
            and self.get_bytes()[j + 1 : j + 2] in b"0123456789"
        ):
            second_timezone = int(self.get_bytes()[j : j + 2].decode("latin1"))
            j += 2
        if second_timezone is None or second_timezone > 59:
            return None

        if self.get_bytes()[j : j + 1] in b"'":
            j += 1
        else:
            return None

        if self.get_bytes()[j : j + 1] == DateStrVisitor.__STR_CLOSE_BRACKET:
            return datestr(self.get_bytes()[i + 1 : j].decode("latin1")), j + 1

        return None

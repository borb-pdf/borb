#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define primitive values used by the PDF object model."""

from __future__ import annotations

import datetime
import typing


class datestr(str):
    """Represent a PDF date string."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def to_datetime(self) -> typing.Optional[datetime.datetime]:
        """Parse the full date and time prefix, with an optional time zone.

        Return None if the prefix does not match. The result is naive without a
        zone, uses the parsed offset for a negative zone, and uses UTC otherwise.

        :raises ValueError: If the matched components do not form a valid date or offset.
        """
        # Remove the leading 'D:' if present
        import copy

        s = str(copy.deepcopy(self))
        if s.startswith("D:"):
            s = s[2:]

        # Regular expression to extract parts
        import re

        match = re.match(
            r"(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})([+\-Z])?(\d{2})?'?(\d{2})?'?",
            s,
        )
        if not match:
            return None

        # extract parts
        year, month, day, hour, minute, second, tz_sign, tz_hour, tz_minute = (
            match.groups()
        )

        # Build naive datetime
        dt: datetime.datetime = datetime.datetime(
            year=int(year),
            month=int(month),
            day=int(day),
            hour=int(hour),
            minute=int(minute),
            second=int(second),
        )

        # Timezone handling
        if tz_sign:
            tz_hour = tz_hour or "00"
            tz_minute = tz_minute or "00"
            offset = datetime.timedelta(hours=int(tz_hour), minutes=int(tz_minute))
            if tz_sign == "-":
                offset = -offset
                dt = dt.replace(tzinfo=datetime.timezone(offset))
            else:
                dt = dt.replace(tzinfo=datetime.timezone.utc)

        # return
        return dt


class name(str):
    """Represent a PDF name, such as a dictionary key or resource identifier."""

    pass


class reference:
    """Identify an indirect object and store any available lookup information."""

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        object_nr: int,
        generation_nr: int,
        byte_offset: typing.Optional[int] = None,
        id: typing.Optional[int] = None,
        index_in_parent_stream: typing.Optional[int] = None,
        is_in_use: bool = True,
        parent_stream_object_nr: typing.Optional[int] = None,
        referenced_object: typing.Optional[PDFType] = None,
    ):
        """Initialize a reference with any known lookup information.

        :param object_nr: The non-negative object number.
        :param generation_nr: The non-negative generation number.
        :param byte_offset: The object's byte offset, if known.
        :param id: An optional application-side identifier.
        :param index_in_parent_stream: The index within its object stream, if known.
        :param is_in_use: Whether the xref entry marks the object as in use.
        :param parent_stream_object_nr: The containing object stream's number, if known.
        :param referenced_object: The resolved object, if available.
        """
        assert object_nr >= 0
        assert generation_nr >= 0
        assert byte_offset is None or byte_offset >= 0
        self.__object_nr: int = object_nr
        self.__generation_nr: int = generation_nr
        self.__byte_offset: typing.Optional[int] = byte_offset
        self.__id: typing.Optional[int] = id
        self.__referenced_object: typing.Optional[PDFType] = referenced_object
        self.__is_in_use: bool = is_in_use
        self.__index_in_parent_stream: typing.Optional[int] = index_in_parent_stream
        self.__parent_stream_object_nr: typing.Optional[int] = parent_stream_object_nr

    #
    # PRIVATE
    #

    def __repr__(self):
        """Return the reference notation and append the byte offset if known."""
        if self.__byte_offset is not None:
            return f"{self.__object_nr} {self.__generation_nr} R @ {self.__byte_offset}"
        return f"{self.__object_nr} {self.__generation_nr} R"

    #
    # PUBLIC
    #

    def get_byte_offset(self) -> typing.Optional[int]:
        """Return the stored byte offset, or None if it is unknown."""
        return self.__byte_offset

    def get_generation_nr(self) -> int:
        """Return the referenced object generation."""
        return self.__generation_nr

    def get_id(self) -> typing.Optional[int]:
        """Return the stored identifier, or None if none was supplied."""
        return self.__id

    def get_index_in_parent_stream(self) -> typing.Optional[int]:
        """Return the index within the containing object stream, or None."""
        return self.__index_in_parent_stream

    def get_object_nr(self) -> int:
        """Return the referenced object number."""
        return self.__object_nr

    def get_parent_stream_object_nr(self) -> typing.Optional[int]:
        """Return the containing object stream number, or None."""
        return self.__parent_stream_object_nr

    def get_referenced_object(self) -> typing.Optional[PDFType]:
        """Return the stored resolved object, or None."""
        return self.__referenced_object

    def is_in_use(self) -> bool:
        """Return whether the xref entry marks this object as in use."""
        return self.__is_in_use


class hexstr(str):
    """Represent a string of hexadecimal digits."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, value):
        """Validate that the string contains only hexadecimal digits.

        :raises AssertionError: If any character is not a hexadecimal digit.
        """
        assert all([c in "0123456789abcdefABCDEF" for c in value])
        super().__init__()

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def to_bytes(self) -> bytes:
        """Decode successive pairs of hexadecimal digits.

        Interpret an unmatched final digit as a byte with that digit's value.
        """
        digits: str = self + "0" if len(self) % 2 else self
        return bytes.fromhex(digits)


class stream(dict):
    """Store a PDF stream dictionary and its encoded or decoded bytes."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, d: typing.Optional[dict] = None):
        """Initialize an empty Flate stream, then copy entries from d if supplied."""
        super().__init__()
        self[name("Bytes")] = bytearray()
        # self[name("DecodedBytes")] = bytearray()
        self[name("Length")] = 0
        self[name("Filter")] = name("FlateDecode")
        if d is not None:
            for k, v in d.items():
                self[k] = v

    #
    # PRIVATE
    #

    def __getitem__(self, item):
        """Read a stream entry, synchronizing stale Flate bytes if needed.

        Only indexed access to Bytes and DecodedBytes triggers synchronization,
        and only for the FL and FlateDecode filters.
        """
        # IF the requested item is not /Bytes or /DecodedBytes
        if item != "Bytes" and item != "DecodedBytes":
            return super().__getitem__(item)

        # IF the stream is compressed using anything other that FlateDecode
        # THEN don't perform auto-sync between /Bytes and /DecodedBytes
        filter: typing.Optional[name] = self.get("Filter", None)  # type: ignore[annotation-unchecked]
        if filter != "FL" and filter != "FlateDecode":
            return super().__getitem__(item)

        # IF the item being requested is /Bytes
        # THEN update (by using /DecodedBytes) if needed
        if item == "Bytes":
            if self.__bytes_is_up_to_date:
                return super().__getitem__(item)
            else:
                import zlib

                self["Bytes"] = zlib.compress(self["DecodedBytes"], 9)
                self.__bytes_is_up_to_date = True
                self.__decoded_bytes_is_up_to_date = True
                return super().__getitem__(item)

        # IF the item being requested is /DecodedBytes
        # THEN update (by using /Bytes) if needed
        if item == "DecodedBytes":
            if self.__decoded_bytes_is_up_to_date:
                return super().__getitem__(item)
            else:
                import zlib

                self["DecodedBytes"] = (
                    bytearray()
                    if len(self["Bytes"]) == 0
                    else zlib.decompress(self["Bytes"])
                )
                self.__bytes_is_up_to_date = True
                self.__decoded_bytes_is_up_to_date = True
                return super().__getitem__(item)

        # default
        return super().__getitem__(item)

    def __setitem__(self, key, value):
        """Set a stream entry and mark the alternate byte representation stale if needed."""
        if key == "Bytes":
            self.__bytes_is_up_to_date = True
            self.__decoded_bytes_is_up_to_date = False
            return super().__setitem__(key, value)
        elif key == "DecodedBytes":
            self.__bytes_is_up_to_date = False
            self.__decoded_bytes_is_up_to_date = True
            return super().__setitem__(key, value)
        else:
            return super().__setitem__(key, value)

    #
    # PUBLIC
    #


PDFType: typing.TypeAlias = typing.Union[
    bool,
    float,
    int,
    name,
    reference,
    str,
    stream,
    typing.Dict[typing.Union[name, str], "PDFType"],
    typing.List["PDFType"],
]

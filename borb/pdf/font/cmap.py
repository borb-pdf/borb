#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read character-to-Unicode mappings from PDF CMap streams."""

from __future__ import annotations

import typing

from borb.pdf.primitives import stream

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import name


class CMap(stream):
    """Store Unicode mappings parsed from a PDF CMap stream."""

    # A PDF hexadecimal string may contain whitespace between its digits.
    __HEX_STRING: str = r"<[0-9a-fA-F\s]+>"

    #
    # CONSTRUCTOR
    #
    def __init__(self, d: typing.Optional[dict] = None):
        """Decode the CMap stream and load its supported character mappings."""
        super().__init__(d=d)
        self.__cmap_name: typing.Optional[name] = None
        self.__character_code_to_character: typing.Dict[int, str] = {}
        self.__character_to_character_code: typing.Dict[str, int] = {}

        # decode stream
        from borb.pdf.visitor.read.compression.decode_stream import decode_stream

        decode_stream(self)

        # parse
        self.__parse_cmap_bytes(self.get("DecodedBytes", b""))

    #
    # PRIVATE
    #

    def __bfchar(self, s: str) -> None:
        """Record individual character-code to Unicode mappings."""
        import re

        # e.g. <815c> <815c> or <0041> <00660069> (fi)
        for source, destination in re.findall(
            rf"({CMap.__HEX_STRING})\s*({CMap.__HEX_STRING})", s
        ):
            code: int = int.from_bytes(CMap.__get_hex_bytes(source), "big")
            # A single character code may represent more than one Unicode character.
            destination_bytes: bytes = CMap.__get_hex_bytes(destination)
            self.__character_code_to_character[code] = destination_bytes.decode(
                "utf-16-be", errors="replace"
            )

    def __bfrange(self, s: str) -> None:
        """Expand ranges of character codes with explicit or consecutive destinations."""
        import re

        # A range maps to either an incrementing byte string or an array of
        # explicit destination strings.
        for first, last, destination in re.findall(
            rf"({CMap.__HEX_STRING})\s*({CMap.__HEX_STRING})\s*"
            rf"({CMap.__HEX_STRING}|\[[^\]]*\])",
            s,
        ):
            first_code: int = int.from_bytes(CMap.__get_hex_bytes(first), "big")
            last_code: int = int.from_bytes(CMap.__get_hex_bytes(last), "big")

            # An array gives one explicit Unicode destination per character code.
            # e.g. <0001> <0003> [<0041> <00660069> <0042>]
            if destination.startswith("["):
                for code, value in zip(
                    range(first_code, last_code + 1),
                    re.findall(CMap.__HEX_STRING, destination),
                ):
                    destination_bytes: bytes = CMap.__get_hex_bytes(value)
                    self.__character_code_to_character[code] = destination_bytes.decode(
                        "utf-16-be", errors="replace"
                    )
                continue

            # e.g. <0001> <0003> <0041>
            # Increment the bytes before decoding them as UTF-16BE. A
            # destination may represent a ligature or a surrogate pair.
            initial_bytes: bytes = CMap.__get_hex_bytes(destination)
            initial_value: int = int.from_bytes(initial_bytes, "big")
            for code in range(first_code, last_code + 1):
                try:
                    value_bytes: bytes = (initial_value + code - first_code).to_bytes(
                        len(initial_bytes), "big"
                    )
                    self.__character_code_to_character[code] = value_bytes.decode(
                        "utf-16-be", errors="replace"
                    )
                except OverflowError:
                    # The consecutive destination no longer fits in the declared
                    # byte string. Record a replacement character for this code.
                    self.__character_code_to_character[code] = "�"

    def __first_character_code(self) -> int:
        """Return the lowest mapped character code.

        :raises ValueError: If the CMap contains no mappings.
        """
        return min(self.__character_code_to_character.keys())

    @staticmethod
    def __get_hex_bytes(s: str) -> bytes:
        """Convert a PDF hexadecimal string to bytes."""
        # Whitespace between hexadecimal digits is not part of the value.
        digits: str = "".join(s[1:-1].split())
        # The PDF specification requires a zero final nibble for odd-length strings.
        if len(digits) % 2:
            digits += "0"
        return bytes.fromhex(digits)

    def __last_character_code(self) -> int:
        """Return the highest mapped character code.

        :raises ValueError: If the CMap contains no mappings.
        """
        return max(self.__character_code_to_character.keys())

    def __parse_cmap_bytes(self, cmap_bytes: bytes) -> None:
        """Read the supported name and character mapping entries from CMap data."""
        import re

        # CMap syntax is token-based, not line-based. Entries and their
        # delimiters may appear on one line or span several lines.
        content: str = re.sub(r"%[^\r\n]*", "", cmap_bytes.decode("latin1"))

        # CMapName
        m: typing.Optional[re.Match] = re.search(
            r"/CMapName\s*(?P<arg>/[^\s]+)\s+def", content
        )
        if m is not None:
            self.__cmap_name = m.group("arg")

        # Parse mapping blocks in their original order.
        for operator, operands in re.findall(
            r"\bbegin(bfchar|bfrange)\b(.*?)\bend\1\b",
            content,
            flags=re.DOTALL,
        ):
            # bfchar associates a single code with each destination.
            if operator == "bfchar":
                self.__bfchar(operands)
                continue

            # bfrange expands consecutive source codes into individual mappings.
            if operator == "bfrange":
                self.__bfrange(operands)

    #
    # PUBLIC
    #

    def get_character(self, character_code: int) -> str:
        """Map a PDF character code to Unicode text.

        Return the Unicode replacement character if the code is unmapped.
        """
        return self.__character_code_to_character.get(character_code, "�")

    def get_character_code(self, character: str) -> int:
        """Map Unicode text to a PDF character code.

        Return -1 if the text is unmapped.
        """
        if len(self.__character_to_character_code) == 0:
            self.__character_to_character_code = {
                v: k for k, v in self.__character_code_to_character.items()
            }
        return self.__character_to_character_code.get(character, -1)

    def get_character_codes(self) -> typing.List[int]:
        """Return the sorted character codes explicitly mapped by this CMap."""
        return sorted(self.__character_code_to_character.keys())

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read character-to-Unicode mappings from PDF CMap streams."""

import typing

from borb.pdf.primitives import stream, name


class CMap(stream):
    """Store Unicode mappings parsed from a PDF CMap stream."""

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
        import re

        # e.g. <815c> <815c>
        m: typing.Optional[re.Match] = re.match(
            "(?P<arg0><[0-9abcdefABCDEF]+>)[ \t]*(?P<arg1><[0-9abcdefABCDEF]+>)", s
        )
        if m is not None:
            arg0: int = int(m.group("arg0")[1:-1], 16)
            try:
                arg1: str = chr(int(m.group("arg1")[1:-1], 16))
            except:
                arg1 = "�"
            self.__character_code_to_character[arg0] = arg1
            return

        # e.g. <27> /quotesingle
        m = re.match(
            "(?P<arg0><[0123456789abcdefABCDEF]+>)[ \t]*(?P<arg1>/[a-zA-Z]+)", s
        )
        if m is not None:
            arg0: int = int(m.group("arg0")[1:-1], 16)  # type: ignore[no-redef]
            arg1: str = m.group("arg1")  # type: ignore[no-redef]
            # TODO
            return

    def __bfrange(self, s: str) -> None:
        # e.g. <0000> <005E> <0020>
        import re

        m: typing.Optional[re.Match] = re.match(
            "(?P<arg0><[0-9abcdefABCDEF]+>)[ \t]*(?P<arg1><[0-9abcdefABCDEF]+>)[ \t]*(?P<arg2><[0-9abcdefABCDEF]+>)",
            s,
        )
        if m is not None:
            arg0: int = int(m.group("arg0")[1:-1], 16)  # type: ignore[no-redef]
            arg1: int = int(m.group("arg1")[1:-1], 16)  # type: ignore[no-redef]
            arg2: int = int(m.group("arg2")[1:-1], 16)  # type: ignore[no-redef]
            for i in range(arg0, arg1 + 1):
                self.__character_code_to_character[i] = chr(arg2 + i - arg0)
        # TODO
        pass

    def __parse_cmap_bytes(self, cmap_bytes: bytes) -> None:
        import re

        lines: typing.List[str] = cmap_bytes.decode("latin1").splitlines()
        i: int = 0
        while i < len(lines):
            line: str = lines[i]

            # CMapName
            m: typing.Optional[re.Match] = re.match("/CMapName *(?P<arg>.+) +def", line)
            if m is not None:
                self.__cmap_name = m.group("arg")
                i += 1
                continue

            # Ordering
            # TODO

            # Registry
            # TODO

            # Supplement
            # TODO

            # <nr> begincodespacerange <hex> <hex> endcodespacerange
            m = re.match(
                "(?P<arg0>[0-9]+) +begincodespacerange +(?P<arg1><[0-9abcdefABCDEF]+>)[ \t]*(?P<arg2><[0-9abcdefABCDEF]+>) +endcodespacerange",
                line,
            )
            if m is not None:
                i += 1
                continue

            # <nr> begincodespacerange
            m = re.match("(?P<arg>[0-9]+) begincodespacerange", line)
            if m is not None:
                j: int = i + 1  # type: ignore[no-redef]
                while j < len(lines) and lines[j] != "endcodespacerange":
                    j += 1
                i = j + 1
                continue

            # <nr> beginbfchar
            m = re.match("(?P<arg>[0-9]+) beginbfchar", line)
            if m is not None:
                j: int = i + 1  # type: ignore[no-redef]
                while j < len(lines) and lines[j] != "endbfchar":
                    self.__bfchar(lines[j])
                    j += 1
                i = j + 1
                continue

            # <nr> beginbfrange
            m = re.match("(?P<arg>[0-9]+) beginbfrange", line)
            if m is not None:
                j: int = i + 1  # type: ignore[no-redef]
                while j < len(lines) and lines[j] != "endbfrange":
                    self.__bfrange(lines[j])
                    j += 1
                i = j + 1
                continue

            # default
            i += 1

    #
    # PUBLIC
    #

    def first_character_code(self) -> int:
        """Return the lowest mapped character code.

        :raises ValueError: If the CMap contains no mappings.
        """
        return min(self.__character_code_to_character.keys())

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

    def last_character_code(self) -> int:
        """Return the highest mapped character code.

        :raises ValueError: If the CMap contains no mappings.
        """
        return max(self.__character_code_to_character.keys())

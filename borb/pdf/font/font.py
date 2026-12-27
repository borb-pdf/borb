#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Represent fonts stored as PDF dictionaries."""

from __future__ import annotations

import typing

from borb.pdf.primitives import name

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class Font(dict):
    """Provide a PDF font dictionary with character-code lookup."""

    #
    # CONSTRUCTOR
    #

    def __init__(self):
        """Initialize the PDF font type and empty character-code caches."""
        super().__init__()
        self[name("Type")] = name("Font")
        self.__character_code_to_character: typing.Dict[int, str] = {}  # type: ignore[annotation-unchecked]
        self.__character_to_character_code: typing.Dict[str, int] = {}  # type: ignore[annotation-unchecked]

    #
    # PRIVATE
    #

    def __build_character_encoding_dictionaries(self) -> None:
        """Populate the forward and reverse character-code caches."""
        # Reuse the mappings if they have already been loaded.
        if len(self.__character_to_character_code) > 0:
            return

        # 9.10.2
        # Mapping Character Codes to Unicode Values
        # A conforming reader can use these methods, in the priority given, to map a character code to a Unicode value.
        # Tagged PDF documents, in particular, shall provide at least one of these methods (see 14.8.2.4.2, "Unicode
        # Mapping in Tagged PDF"):
        # •If the font dictionary contains a ToUnicode CMap (see 9.10.3, "ToUnicode CMaps"), use that CMap to
        # convert the character code to Unicode.
        if self.get("ToUnicode", None) is not None:
            cmap = self.get("ToUnicode")
            from borb.pdf.font.cmap import CMap

            assert isinstance(cmap, CMap)
            # Iterate over actual mappings instead of assuming the CMap is
            # nonempty and covers a contiguous range of character codes.
            codes: typing.List[int] = cmap.get_character_codes()
            for k in codes:
                v: str = cmap.get_character(character_code=k)
                self.__character_code_to_character[k] = v
                # Preserve all source codes in the forward map, but keep the
                # first matching code for reverse lookups.
                self.__character_to_character_code.setdefault(v, k)

            # An empty ToUnicode map provides no information. Continue with
            # the font's encoding when one is available.
            if codes:
                return

        # •If the font is a simple font that uses one of the predefined encodings MacRomanEncoding,
        # MacExpertEncoding, or WinAnsiEncoding, or that has an encoding whose Differences array includes
        # only character names taken from the Adobe standard Latin character set and the set of named characters
        # in the Symbol font (see Annex D):
        from borb.pdf.font.simple_font.simple_font import SimpleFont

        if isinstance(self, SimpleFont) and self.__get_encoding_or_base_encoding() in [
            "MacRomanEncoding",
            "MacExpertEncoding",
            "StandardEncoding",
            "Symbol",
            "WinAnsiEncoding",
            "ZapfDingbats",
        ]:

            # fmt: off
            from borb.pdf.font.common_font_encondings import CommonFontEncodings
            encoding_name: str = self.__get_encoding_or_base_encoding()
            encoding_character_code_to_name: typing.Dict[int, str] = {}
            if encoding_name == "MacRomanEncoding":
                encoding_character_code_to_name = CommonFontEncodings.MACROMAN_CHARACTER_CODE_TO_CHARACTER_NAME
            elif encoding_name == "MacExpertEncoding":
                encoding_character_code_to_name = CommonFontEncodings.MACEXPERT_CHARACTER_CODE_TO_CHARACTER_NAME
            elif encoding_name == "StandardEncoding":
                encoding_character_code_to_name = CommonFontEncodings.STANDARD_ENCODING_CHARACTER_CODE_TO_CHARACTER_NAME
            elif encoding_name == "Symbol":
                encoding_character_code_to_name = CommonFontEncodings.SYMBOL_CHARACTER_CODE_TO_CHARACTER_NAME
            elif encoding_name == "WinAnsiEncoding":
                encoding_character_code_to_name = CommonFontEncodings.WINANSI_CHARACTER_CODE_TO_CHARACTER_NAME
            elif encoding_name == "ZapfDingbats":
                encoding_character_code_to_name = CommonFontEncodings.ZAPFDINGBATS_CHARACTER_CODE_TO_CHARACTER_NAME
            # fmt: on

            # fmt: off
            differences_character_code_to_name: typing.Dict[int, str] = {}
            differences: typing.List[PDFType] = []
            if isinstance(self.get('Encoding', None), dict) and isinstance(self.get('Encoding', {}).get('Differences', None), typing.List):
                differences = self.get("Encoding", {}).get("Differences", [])
            i: int = 0
            while i < len(differences):
                assert isinstance(differences[i], int)
                j: int = i + 1
                while j < len(differences) and isinstance(differences[j], name):
                    k: int = differences[i] + (j - i - 1)                   # type: ignore[no-redef, operator]
                    differences_character_code_to_name[k] = differences[j]  # type: ignore[assignment]
                    j += 1
                i = j
            # fmt: on

            from borb.pdf.font.adobe_glyph_list import AdobeGlyphList

            first_char: int = self.get("FirstChar", 0)
            last_char: int = self.get("LastChar", 255)
            for k in range(first_char, last_char + 1):
                # a) Map the character code to a character name according to Table D.1 and the font’s Differences
                # array.
                # fmt: off
                v_name: str = differences_character_code_to_name.get(k, None) or encoding_character_code_to_name.get(k, ".notdef")  # type: ignore[arg-type]
                # fmt: on

                # b) Look up the character name in the Adobe Glyph List (see the Bibliography) to obtain the
                # corresponding Unicode value.
                # fmt: off
                v: str = AdobeGlyphList.ADOBE_CHARACTER_NAME_TO_CHARACTER.get(v_name, "�")  # type: ignore[no-redef]
                self._Font__character_code_to_character[k] = v  # type: ignore[attr-defined]
                self._Font__character_to_character_code[v] = k  # type: ignore[attr-defined]
                # fmt: on

            return

        # If the font is a composite font that uses one of the predefined CMaps listed in Table 118 (except Identity–H
        # and Identity–V) or whose descendant CIDFont uses the Adobe-GB1, Adobe-CNS1, Adobe-Japan1, or
        # Adobe-Korea1 character collection:
        # a) Map the character code to a character identifier (CID) according to the font’s CMap.
        # b) Obtain the registry and ordering of the character collection used by the font’s CMap (for example,
        # Adobe and Japan1) from its CIDSystemInfo dictionary.
        # c) Construct a second CMap name by concatenating the registry and ordering obtained in step (b) in
        # the format registry–ordering–UCS2 (for example, Adobe–Japan1–UCS2).
        # d) Obtain the CMap with the name constructed in step (c) (available from the ASN Web site; see the
        # Bibliography).
        # e) Map the CID obtained in step (a) according to the CMap obtained in step (d), producing a
        # Unicode value.
        # NOTE
        # Type 0 fonts whose descendant CIDFonts use the Adobe-GB1, Adobe-CNS1, Adobe-Japan1, or Adobe-
        # Korea1 character collection (as specified in the CIDSystemInfo dictionary) shall have a supplement number
        # corresponding to the version of PDF supported by the conforming reader. See Table 3 for a list of the character
        # collections corresponding to a given PDF version. (Other supplements of these character collections can be
        # used, but if the supplement is higher-numbered than the one corresponding to the supported PDF version,
        # only the CIDs in the latter supplement are considered to be standard CIDs.)
        # If these methods fail to produce a Unicode value, there is no way to determine what the character code
        # represents in which case a conforming reader may choose a character code of their choosing.
        # TODO

    def __get_encoding_or_base_encoding(self) -> name:
        """Return the named base or direct encoding, defaulting to StandardEncoding."""
        # /Encoding /BaseEncoding
        if (
            "Encoding" in self
            and isinstance(self["Encoding"], dict)
            and "BaseEncoding" in self["Encoding"]
            and isinstance(self["Encoding"]["BaseEncoding"], name)
        ):
            return self["Encoding"]["BaseEncoding"]

        # /Encoding
        if "Encoding" in self and isinstance(self["Encoding"], name):
            return self["Encoding"]

        # return
        return name("StandardEncoding")

    #
    # PUBLIC
    #

    def get_character(self, character_code: int) -> str:
        """Map a font character code to Unicode text.

        Return the Unicode replacement character if the code is unmapped.
        """
        self.__build_character_encoding_dictionaries()
        return self.__character_code_to_character.get(character_code, "�")

    def get_character_code(self, character: str) -> int:
        """Map Unicode text to the corresponding font character code.

        Return -1 if the text is unmapped.
        """
        self.__build_character_encoding_dictionaries()
        return self.__character_to_character_code.get(character, -1)

    def get_width(
        self,
        text: str,
        character_spacing: float = 0,
        font_size: float = 12,
        word_spacing: float = 0,
    ) -> int:
        """Return zero as the default text advance.

        Subclasses implement measurement using their font metrics.
        """
        return 0

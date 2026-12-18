#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Subset an embedded TrueType font without renumbering its glyphs."""

import copy
import io
import typing
import zlib

from borb.pdf.font.font import Font
from borb.pdf.primitives import name, stream
from borb.pdf.visitor.read.compression.decode_stream import decode_stream


class TrueTypeFontSubsetter:
    """Replace the embedded font program on a copy of an Identity-mapped font."""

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
    def subset(font: Font, glyph_ids: typing.Iterable[int]) -> Font:
        """Return a font with a subsetted FontFile2 and unchanged glyph IDs.

        This supports embedded CIDFontType2 fonts using Identity-H or Identity-V
        and an explicit Identity CIDToGIDMap. It copies the dictionaries on the
        path to FontFile2 and leaves the original font and stream untouched.
        Callers must supply every used glyph ID across all uses of the font.

        :param font: Identity-mapped borb Font with an embedded TrueType program.
        :param glyph_ids: Used glyph IDs in the original TrueType program.
        :return: Font copy with a replacement FontFile2 stream.
        :raises ValueError: If the font cannot be subsetted or a glyph ID is invalid.
        """
        from fontTools import subset  # type: ignore[import-not-found,import-untyped]
        from fontTools.ttLib import TTFont  # type: ignore[import-not-found,import-untyped]

        if font.get("Subtype") != "Type0" or font.get("Encoding") not in (
            "Identity-H",
            "Identity-V",
        ):
            raise ValueError(
                "Expected a Type0 font with Identity-H or Identity-V encoding."
            )

        descendants = font.get("DescendantFonts")
        if not isinstance(descendants, list) or len(descendants) != 1:
            raise ValueError("Expected exactly one descendant font.")
        descendant = descendants[0]
        if (
            not isinstance(descendant, dict)
            or descendant.get("Subtype") != "CIDFontType2"
            or descendant.get("CIDToGIDMap") != "Identity"
        ):
            raise ValueError(
                "Expected a CIDFontType2 descendant with an Identity CIDToGIDMap."
            )

        descriptor = descendant.get("FontDescriptor")
        if not isinstance(descriptor, dict):
            raise ValueError("Expected a FontDescriptor dictionary.")
        embedded_font = descriptor.get("FontFile2")
        if not isinstance(embedded_font, stream) or embedded_font.get("F") is not None:
            raise ValueError("Expected an embedded FontFile2 stream.")

        used_glyphs: typing.Set[int] = set()
        for glyph_id in glyph_ids:
            if type(glyph_id) is not int or glyph_id < 0:
                raise ValueError("Glyph IDs must be non-negative integers.")
            used_glyphs.add(glyph_id)
        if not used_glyphs:
            raise ValueError("At least one used glyph ID is required.")

        # decode_stream can cache data on its argument. Preserve the cache
        # flags on the copy, since constructing a stream can reset them.
        font_stream_copy = stream(dict(embedded_font.items()))
        vars(font_stream_copy).update(vars(embedded_font))
        original_bytes = bytes(decode_stream(font_stream_copy)["DecodedBytes"])

        options = subset.Options()
        options.glyph_names = True
        options.notdef_glyph = True
        options.notdef_outline = True
        options.recalc_timestamp = False
        options.retain_gids = True

        output = io.BytesIO()
        with TTFont(io.BytesIO(original_bytes), recalcTimestamp=False) as ttf:
            if "glyf" not in ttf:
                raise ValueError("FontFile2 does not contain TrueType outlines.")
            if "OS/2" in ttf and ttf["OS/2"].fsType & 0x0100:
                raise ValueError("The embedded font does not permit subsetting.")
            if max(used_glyphs) >= len(ttf.getGlyphOrder()):
                raise ValueError(
                    "A glyph ID is outside the embedded font's glyph order."
                )

            subsetter = subset.Subsetter(options)
            subsetter.populate(gids=sorted(used_glyphs))
            subsetter.subset(ttf)
            ttf.save(output)

        subset_bytes = output.getvalue()
        compressed = zlib.compress(subset_bytes, 9)
        replacement = stream(
            {
                name("Bytes"): compressed,
                name("Filter"): name("FlateDecode"),
                name("Length"): len(compressed),
                name("Length1"): len(subset_bytes),
            }
        )
        if "Type" in embedded_font:
            replacement[name("Type")] = embedded_font["Type"]

        new_descriptor = copy.copy(descriptor)
        new_descriptor[name("FontFile2")] = replacement
        new_descendant = copy.copy(descendant)
        new_descendant[name("FontDescriptor")] = new_descriptor
        new_font = copy.copy(font)
        new_font[name("DescendantFonts")] = [new_descendant]
        return new_font

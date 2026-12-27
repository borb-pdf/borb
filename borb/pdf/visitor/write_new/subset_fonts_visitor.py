#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Subset embedded TrueType fonts during PDF writing."""

from __future__ import annotations

import typing

from borb.pdf.font.font import Font
from borb.pdf.font.subsetting.font_usage import FontUsage
from borb.pdf.font.subsetting.true_type_font_subsetter import TrueTypeFontSubsetter
from borb.pdf.primitives import reference, stream
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.visitor.node_visitor import NodeVisitor


class SubsetFontsVisitor(WriteNewVisitor):
    """Update embedded font streams after cross-reference creation."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, root: typing.Optional[NodeVisitor] = None) -> None:
        """Initialize the visitor and its one-use guard."""
        super().__init__(root=root)
        self.__has_been_used: bool = False

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def visit(self, node: typing.Any) -> bool:
        """Subset embedded TrueType font streams in place before serialization.

        Collect glyph usage across pages once the cross-reference table is
        available. Update the existing stream objects so their references remain
        valid. Leave serialization to the other write visitors.

        :param node: Object currently being dispatched by the write facade.
        :return: False so dispatch continues.
        """
        # IF whatever we've been passed is not a Document
        # THEN return
        from borb.pdf import Document

        if not isinstance(node, Document):
            return False

        # IF the XREF has not yet been built
        # THEN return
        if len(node.get("XRef", [])) == 0:
            return False

        # IF we have already done font subsetting
        # THEN do not try to do so again
        if self.__has_been_used:
            return False
        self.__has_been_used = True

        # loop over pages gather font information
        glyph_ids_by_font: typing.Dict[int, typing.Set[int]] = {}
        incomplete_font_ids: typing.Set[int] = set()
        for page_nr in range(node.get_number_of_pages()):
            page = node.get_page(page_nr)
            for font_id, glyph_ids in FontUsage.get_glyph_ids_by_font_id(
                page=page
            ).items():
                # None marks a font whose glyph IDs were not fully tracked.
                if glyph_ids is None:
                    incomplete_font_ids.add(font_id)
                    continue
                glyph_ids_by_font.setdefault(font_id, set()).update(glyph_ids)

        # prepare replacement streams only for fonts tracked on every page
        font_file_stream_ids_to_replacement_streams: typing.Dict[int, stream] = {}
        for ref in node.get("XRef", []):
            if not isinstance(ref, reference):
                continue
            original_font = ref.get_referenced_object()
            if not isinstance(original_font, Font):
                continue
            font_id = id(original_font)
            # An unused font has no recorded glyph IDs to subset.
            if font_id not in glyph_ids_by_font:
                continue

            # Incomplete usage could remove glyphs needed by another page.
            if font_id in incomplete_font_ids:
                continue
            subset_font = TrueTypeFontSubsetter.subset(
                font=original_font, glyph_ids=glyph_ids_by_font[font_id]
            )
            font_file_stream_id = id(
                original_font["DescendantFonts"][0]["FontDescriptor"]["FontFile2"]
            )
            font_file_stream: stream = subset_font["DescendantFonts"][0][
                "FontDescriptor"
            ]["FontFile2"]
            font_file_stream_ids_to_replacement_streams[font_file_stream_id] = (
                font_file_stream
            )

        # perform the replacement
        for ref in node.get("XRef", []):
            if not isinstance(ref, reference):
                continue
            original_stream = ref.get_referenced_object()
            if not isinstance(original_stream, stream):
                continue
            # Replace only the original FontFile2 streams selected above.
            replacement_stream = font_file_stream_ids_to_replacement_streams.get(
                id(original_stream)
            )
            if replacement_stream is None:
                continue
            original_stream["Bytes"] = replacement_stream["Bytes"]
            original_stream["Length"] = replacement_stream["Length"]
            original_stream["Length1"] = replacement_stream["Length1"]

        return False

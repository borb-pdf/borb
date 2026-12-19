#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Subset embedded TrueType fonts during PDF writing."""

import typing

from borb.pdf.font.subsetting.font_usage import FontUsage
from borb.pdf.font.subsetting.true_type_font_subsetter import TrueTypeFontSubsetter
from borb.pdf.primitives import reference, stream
from borb.pdf.visitor.node_visitor import NodeVisitor
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor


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
        :return: False if skipped; otherwise None so dispatch continues.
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
        for page_nr in range(node.get_number_of_pages()):
            page = node.get_page(page_nr)
            for font_id, glyph_ids in FontUsage.get_glyph_ids_by_font_id(
                page=page
            ).items():
                glyph_ids_by_font.setdefault(font_id, set()).update(glyph_ids)

        # now we have all the chars per Font object
        # we can go about replacing streams
        font_file_stream_ids_to_replacement_streams = {}
        for ref in node.get("XRef", []):
            if not isinstance(ref, reference):
                continue
            ref_obj_id: int = id(ref.get_referenced_object())
            if ref_obj_id not in glyph_ids_by_font:
                continue
            original_font = ref.get_referenced_object()
            subset_font = TrueTypeFontSubsetter.subset(
                font=original_font, glyph_ids=glyph_ids_by_font[ref_obj_id]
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
            ref_obj_id: int = id(ref.get_referenced_object())
            if ref_obj_id not in font_file_stream_ids_to_replacement_streams:
                continue

            # change the referenced object
            original_stream = ref.get_referenced_object()
            replacement_stream = font_file_stream_ids_to_replacement_streams.get(
                id(original_stream)
            )
            if replacement_stream is None:
                continue
            original_stream["Bytes"] = replacement_stream["Bytes"]
            original_stream["Length"] = replacement_stream["Length"]
            original_stream["Length1"] = replacement_stream["Length1"]

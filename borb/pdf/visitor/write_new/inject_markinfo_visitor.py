#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Add MarkInfo when the requested conformance requires tagged PDF."""

from __future__ import annotations

import typing

from borb.pdf.primitives import name
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.conformance import Conformance


class InjectMarkInfoVisitor(WriteNewVisitor):
    """Add MarkInfo when the requested conformance requires tagged PDF."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def visit(self, node: typing.Any) -> typing.Optional[typing.Any]:
        """Add MarkInfo when the requested conformance requires tagged PDF.

        Return True if the visitor handled the node; otherwise, return False.
        """
        # check whether this is a document
        from borb.pdf.document import Document

        if not isinstance(node, Document):
            return False
        conformance: typing.Optional[Conformance] = node.get_conformance_at_create()
        if conformance is None:
            return False
        if not conformance.requires_tagged_pdf():
            return False
        if "Trailer" not in node:
            return False
        if "Root" not in node["Trailer"]:
            return False

        # get Catalog
        catalog: typing.Dict[typing.Union[name, str], typing.Any] = node["Trailer"][
            "Root"
        ]

        # IF MarkInfo is already present
        # THEN skip
        if "MarkInfo" in catalog:
            if (
                isinstance(catalog.get("MarkInfo"), dict)
                and catalog.get("MarkInfo").get("Marked", False) == True  # type: ignore[union-attr]
            ):
                return False

        # add MarkInfo
        if catalog.get("MarkInfo", {}).get("Marked", False) == False:
            catalog[name("MarkInfo")] = {name("Marked"): True}

        # call root
        super().go_to_root_and_visit(node=node)

        # return
        return True

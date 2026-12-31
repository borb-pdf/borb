#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Replace indirect references with their targets under a document trailer."""

from __future__ import annotations

import typing

from borb.pdf.primitives import reference
from borb.pdf.visitor.read.read_visitor import ReadVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class DeferredReferenceVisitor(ReadVisitor):
    """Replace indirect references with their targets under a document trailer."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, root: typing.Optional[ReadVisitor] = None) -> None:
        """Initialize the reference visitor with an optional parent.

        :param root: The immediate parent visitor, if any.
        """
        super().__init__()
        super().__init__(root=root)

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def visit(self, node: typing.Any) -> typing.Optional[typing.Any]:
        """Replace references under a document's trailer with their targets in place.

        Return the input document, or the unchanged input for other node types.
        """
        from borb.pdf.document import Document
        from borb.pdf.visitor.read.dict_visitor import DictVisitor

        if not isinstance(node, Document):
            return node

        # stack
        stk: typing.List[PDFType] = [node["Trailer"]]
        done_ids: typing.Set[int] = set()
        while len(stk) > 0:

            m: PDFType = stk[0]
            stk.pop(0)

            # avoid circles
            if id(m) in done_ids:
                continue
            done_ids.add(id(m))

            # handle parent link for dictionaries
            if isinstance(m, dict):
                # IF this is a file specification with an embedded file
                # THEN interpret the Unicode filename and description
                if isinstance(m.get("EF"), (dict, reference)):
                    DictVisitor._reinterpret_embedded_file_specification(m)
                for k, v in m.items():
                    if isinstance(v, reference):
                        m[k] = v.get_referenced_object()  # type: ignore[assignment]
                    # IF the name tree contains embedded files
                    # THEN interpret its names as text once the targets are known
                    if k == "EmbeddedFiles" and isinstance(m[k], dict):
                        DictVisitor._reinterpret_embedded_file_names(m[k])
                    if isinstance(m[k], dict) or isinstance(m[k], list):
                        if id(m[k]) not in done_ids:
                            stk += [m[k]]

            # handle parent link for lists
            if isinstance(m, list):
                for i, v in enumerate(m):
                    if isinstance(v, reference):
                        m[i] = v.get_referenced_object()  # type: ignore[assignment]
                    if isinstance(m[i], dict) or isinstance(m[i], list):
                        if id(m[i]) not in done_ids:
                            stk += [m[i]]

        # return
        return node

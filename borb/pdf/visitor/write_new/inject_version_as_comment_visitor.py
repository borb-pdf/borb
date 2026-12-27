#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Insert borb version and licensing comments once, after the first KiB."""

from __future__ import annotations

import typing

from borb.pdf import License
from borb.pdf.visitor.write_new.write_new_visitor import WriteNewVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.visitor.node_visitor import NodeVisitor


class InjectVersionAsCommentVisitor(WriteNewVisitor):
    """Insert borb version and licensing comments once, after the first KiB."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, root: typing.Optional[NodeVisitor] = None) -> None:
        """
        Initialize a new instance of `InjectVersionAsCommentVisitor`.

        This constructor prepares the visitor to inject a version and license comment
        block into a PDF during serialization. It optionally accepts a root `NodeVisitor`,
        allowing this visitor to participate in a composite visitor hierarchy and delegate
        traversal when required.

        An internal flag (`__has_been_used`) ensures the comment is inserted only once,
        maintaining idempotent behavior across multiple visits.

        :param root: An optional `NodeVisitor` instance representing the root of the visitor
                     hierarchy, often used to manage shared context or data among multiple
                     visitors. Defaults to `None`.
        """
        super().__init__(root=root)
        self.__has_been_used: bool = False

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def visit(self, node: typing.Any) -> typing.Optional[typing.Any]:
        """Insert borb version and licensing comments once, after the first KiB.

        Return True if the visitor handled the node; otherwise, return False.
        """
        # IF we are not processing a ReferencedObject type
        # THEN return
        from borb.pdf.visitor.write_new.document_visitor import ReferencedObjectType

        if not isinstance(node, ReferencedObjectType):
            return False

        # IF the version info has already been embedded in the PDF
        # THEN do not do so again
        if self.__has_been_used:
            return False

        # IF we are in the first 1Kb
        # THEN do nothing
        N: int = len(self.bytes())
        if N < 1024:
            return False

        # append bytes
        from borb.pdf import Version

        if License.get_company():
            self._append_newline_to_output_stream()
            self._append_bytes_or_str(
                f"% borb\n"
                f"% version {Version.get_current_version()}\n"
                f"% Licensed to {License.get_company()}"
                "\n"
                "\n"
            )
        else:
            self._append_newline_to_output_stream()
            self._append_bytes_or_str(
                f"% borb\n"
                f"% version {Version.get_current_version()}\n"
                f"% AGPL"
                "\n"
                "\n"
            )

        self.__has_been_used = True

        # call root
        super().go_to_root_and_visit(node=node)

        # return
        return True

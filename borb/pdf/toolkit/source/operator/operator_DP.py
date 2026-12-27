#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'DP' PDF operator.

The operands are a tag and a property dictionary or resource name.
"""

from __future__ import annotations

import typing

from borb.pdf.primitives import name
from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
    from borb.pdf.toolkit.source.operator.source import (
        Source,
    )


class OperatorDP(Operator):
    """Handler for the 'DP' PDF operator.

    In PDF, this operator is used to mark a point with a property list.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def apply(
        self,
        operands: typing.List[PDFType],
        page: Page,
        source: Source,
    ) -> None:
        """Read the tag and property operands without emitting a marked-content point."""
        assert isinstance(operands[0], name)
        assert isinstance(operands[1], dict) or isinstance(operands[1], name)
        tag: name = operands[0]
        property_dictionary: typing.Dict[typing.Union[name, str], PDFType] = {}
        if isinstance(operands[1], dict):
            property_dictionary = operands[1]
        if isinstance(operands[1], name):
            resource = source.get_resource(
                resource_name=operands[1], resource_type="Properties"
            )
            if isinstance(resource, dict):
                property_dictionary = resource
        # TODO
        pass

    def get_name(self) -> str:
        """Return the operator token 'DP'."""
        return "DP"

    def get_number_of_operands(self) -> int:
        """Return 2; this operator takes two operands."""
        return 2

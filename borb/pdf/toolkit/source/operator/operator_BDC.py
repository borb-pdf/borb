#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'BDC' PDF operator.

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


class OperatorBDC(Operator):
    """Handler for the 'BDC' PDF operator.

    In PDF, this operator is used to begin marked content with a property list.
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
        """Read the tag and property operands without beginning a marked-content sequence."""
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
        """Return the operator token 'BDC'."""
        return "BDC"

    def get_number_of_operands(self) -> int:
        """Return 2; this operator takes two operands."""
        return 2

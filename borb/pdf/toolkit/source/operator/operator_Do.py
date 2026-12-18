#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'Do' PDF operator.

The single operand names an entry in the page’s XObject resources.
"""

import typing

from borb.pdf.page import Page
from borb.pdf.primitives import PDFType, name
from borb.pdf.toolkit.source.operator.operator import Operator
from borb.pdf.toolkit.source.operator.source import (
    Source,
)


class OperatorDo(Operator):
    """Handler for the 'Do' PDF operator.

    In PDF, this operator is used to paint the named XObject.
    """

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __cross(
        m: typing.List[typing.List[float]], v: typing.List[float]
    ) -> typing.List[float]:
        x: float = v[0]
        y: float = v[1]
        z: float = v[2]
        x2 = x * m[0][0] + y * m[1][0] + z * m[2][0]
        y2 = x * m[0][1] + y * m[1][1] + z * m[2][1]
        z2 = x * m[0][2] + y * m[1][2] + z * m[2][2]
        return [x2, y2, z2]

    #
    # PUBLIC
    #

    def apply(
        self,
        operands: typing.List[PDFType],
        page: Page,
        source: Source,
    ) -> None:
        """Emit an image event for a named image XObject; ignore other XObject types."""
        # look up XObject
        assert isinstance(operands[0], name)
        xobject_resource_name: name = operands[0]
        xobject: typing.Optional[PDFType] = (
            page.get("Resources", {})
            .get("XObject", {})
            .get(xobject_resource_name, None)
        )

        # /Image
        if (
            xobject is not None
            and isinstance(xobject, dict)
            and xobject.get("Subtype", None) == "Image"
        ):

            # calculate position
            v: typing.List[float] = OperatorDo.__cross(
                m=source.transformation_matrix, v=[0, 0, 1]
            )
            x: float = v[0]
            y: float = v[1]

            # calculate display size
            v = OperatorDo.__cross(m=source.transformation_matrix, v=[1, 1, 0])
            width: float = max(abs(v[0]), 1)
            height: float = max(abs(v[1]), 1)

            # call rendering method
            source.image(
                x=x,
                y=y,
                width=width,
                height=height,
                image=xobject["Bytes"],
                xobject_resource=xobject_resource_name,
            )
            return

        # /Form
        # TODO

        # /PS
        # TODO

        pass

    def get_name(self) -> str:
        """Return the operator token 'Do'."""
        return "Do"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

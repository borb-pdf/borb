#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Handle the 'Do' PDF operator.

The single operand names an entry in the active XObject resources.
"""

from __future__ import annotations

import typing

from borb.pdf.primitives import name, stream
from borb.pdf.toolkit.source.operator.operator import Operator

if typing.TYPE_CHECKING:
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType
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
    def __apply_form(form: stream, page: Page, source: Source) -> None:
        """Interpret a Form XObject with its matrix and isolated graphics state."""
        from borb.pdf.toolkit.source.operator.operator_cm import Operatorcm
        from borb.pdf.toolkit.source.operator.operator_q import Operatorq
        from borb.pdf.toolkit.source.operator.operator_ucase_q import OperatorQ
        from borb.pdf.visitor.read.compression.decode_stream import decode_stream

        # Repeated painting of the same form is valid, but a form may not
        # invoke itself while it is already on the resource stack.
        if any(scope is form for scope in source.resource_stack):
            raise ValueError("A Form XObject contains a recursive reference.")
        # Limit recursive form interpretation to the supported nesting depth.
        if sum(isinstance(scope, stream) for scope in source.resource_stack) >= 64:
            raise ValueError("The Form XObject nesting depth exceeds 64.")
        # An explicit form resource dictionary must be usable; only an absent
        # Resources entry permits the legacy page-level fallback.
        if "Resources" in form and not isinstance(form["Resources"], dict):
            raise ValueError("A Form XObject requires a resource dictionary.")
        matrix = form.get("Matrix", [1, 0, 0, 1, 0, 0])
        # The form matrix must be an array.
        if not isinstance(matrix, list):
            raise ValueError("A Form XObject requires a six-number matrix.")

        # PDF transformation matrices contain six operands.
        if len(matrix) != 6:
            raise ValueError("A Form XObject requires a six-number matrix.")

        # All six operands must be numeric.
        if not all((isinstance(value, (int, float)) for value in matrix)):
            raise ValueError("A Form XObject requires a six-number matrix.")
        content_stream_bytes = bytes(decode_stream(form).get("DecodedBytes", b""))

        # Implicit q/Q around Do. A private stack prevents an unbalanced Q
        # inside a form from consuming a saved graphics state of its caller.
        previous_stack = source.graphics_state_stack
        previous_path = source.path
        previous_compatibility_section = source.is_in_compatibility_section
        source.graphics_state_stack = []
        Operatorq().apply(operands=[], page=page, source=source)
        saved_state = source.graphics_state_stack.pop()
        source.path = []
        source.is_in_compatibility_section = False
        try:
            Operatorcm().apply(operands=matrix, page=page, source=source)
            # The same Source and operators process the form. BBox clipping
            # and transparency group compositing are not yet interpreted.
            source.process(
                what=content_stream_bytes, resource_stack=source.resource_stack + [form]
            )
        finally:
            source.graphics_state_stack = [saved_state]
            OperatorQ().apply(operands=[], page=page, source=source)
            source.graphics_state_stack = previous_stack
            source.path = previous_path
            source.is_in_compatibility_section = previous_compatibility_section

    @staticmethod
    def __apply_image(image: dict, resource_name: name, source: Source) -> None:
        """Emit the image using the transformed bounds of its unit square."""
        x, y, width, height = source.get_image_bounds()
        source.image(
            x=x,
            y=y,
            width=width,
            height=height,
            image=image["Bytes"],
            xobject_resource=resource_name,
        )

    #
    # PUBLIC
    #

    def apply(
        self,
        operands: typing.List[PDFType],
        page: Page,
        source: Source,
    ) -> None:
        """Paint a named image or interpret a named Form XObject."""
        assert isinstance(operands[0], name)
        xobject = source.get_resource(
            resource_name=operands[0], resource_type="XObject"
        )
        # An unresolved name (or non-dictionary resource) cannot be painted.
        if not isinstance(xobject, dict):
            return

        # /Image
        if xobject.get("Subtype") == "Image":
            OperatorDo.__apply_image(
                image=xobject, resource_name=operands[0], source=source
            )
            return

        # /Form: interpret the nested stream rather than treating it as pixels.
        if isinstance(xobject, stream) and xobject.get("Subtype") == "Form":
            OperatorDo.__apply_form(form=xobject, page=page, source=source)
            return

        # /PS
        # TODO

    def get_name(self) -> str:
        """Return the operator token 'Do'."""
        return "Do"

    def get_number_of_operands(self) -> int:
        """Return 1; this operator takes one operand."""
        return 1

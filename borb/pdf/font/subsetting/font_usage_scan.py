#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""Identify the font resources used by each page's content streams."""

import typing
import zlib

from borb.pdf.document import Document
from borb.pdf.primitives import reference, stream
from borb.pdf.visitor.write_new.content_tokens import (
    ContentTokens,
    IncompleteContentScan,
)


class FontUsageScan:
    """Discover resolved font dictionaries used by text-showing operators."""

    _OTHER_OPERATORS = frozenset(
        b"BT ET Tc Tw Tz TL Tr Ts Td TD Tm T* cm w J j M d ri i "
        b"m l c v y h re S s f F f* B B* b b* n W W* "
        b"CS cs G g RG rg K k SC sc SCN scn sh MP DP BMC BDC EMC BX EX".split()
    )
    __MAX_CONTENT_BYTES: int = 64 * 1024 * 1024

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def _decode(content: typing.Any) -> bytes:
        import copy

        content = FontUsageScan._resolve(content)
        if not isinstance(content, stream) or content.get("F") is not None:
            raise IncompleteContentScan("Unsupported content stream")

        # Accessing /Bytes on a borb stream can synchronize its backing data.
        # Do that on a shallow copy so discovery leaves the PDF untouched.
        value = copy.copy(content)
        filter_name = FontUsageScan._resolve(value.get("Filter"))
        if filter_name is None:
            raw = value.get("Bytes") or value.get("DecodedBytes") or b""
            if len(raw) > FontUsageScan.__MAX_CONTENT_BYTES:
                raise IncompleteContentScan("Oversized content stream")
            return bytes(raw)
        if filter_name not in ("FlateDecode", "FL") or value.get("DecodeParms"):
            raise IncompleteContentScan("Unsupported content stream filter")
        try:
            compressed = value["Bytes"]
            if not compressed:
                return b""
            decoder = zlib.decompressobj()
            raw = decoder.decompress(compressed, FontUsageScan.__MAX_CONTENT_BYTES + 1)
        except zlib.error as exc:
            raise IncompleteContentScan("Invalid Flate content stream") from exc
        if (
            len(raw) > FontUsageScan.__MAX_CONTENT_BYTES
            or not decoder.eof
            or decoder.unused_data
        ):
            raise IncompleteContentScan("Invalid or oversized Flate content stream")
        return raw

    @staticmethod
    def _resolve(value: typing.Any) -> typing.Any:
        seen: typing.Set[int] = set()
        while isinstance(value, reference):
            if id(value) in seen:
                raise IncompleteContentScan("Cyclic resource reference")
            seen.add(id(value))
            value = value.get_referenced_object()
            if value is None:
                raise IncompleteContentScan("Unresolved resource reference")
        return value

    @staticmethod
    def _resource(resources: dict, category: str, resource_name: str) -> dict:
        entries = FontUsageScan._resolve(resources.get(category))
        if not isinstance(entries, dict):
            raise IncompleteContentScan(f"Missing /{category} resource dictionary")
        target = FontUsageScan._resolve(entries.get(resource_name))
        if not isinstance(target, dict):
            raise IncompleteContentScan(f"Unresolved /{category} /{resource_name}")
        return target

    @staticmethod
    def _scan(
        active_font: typing.Optional[dict],
        budget: typing.List[int],
        content: bytes,
        forms: typing.Tuple[int, ...],
        resources: dict,
        used: typing.Dict[int, dict],
        visited_forms: typing.Set[typing.Tuple[int, int]],
    ) -> None:
        budget[0] -= len(content)
        if budget[0] < 0:
            raise IncompleteContentScan("Content scan budget exceeded")
        if not isinstance(resources, dict) or resources.get("Pattern"):
            raise IncompleteContentScan("Unsupported resource scope or pattern")

        stack: typing.List[typing.Optional[dict]] = []
        for operator, args in ContentTokens(content).operations():
            kinds = [kind for kind, _ in args]
            if operator in _OTHER_OPERATORS:
                continue
            if operator == b"Tf" and kinds == ["name", "number"]:
                active_font = FontUsageScan._resource(resources, "Font", args[0][1])
                continue
            if operator == b"q" and not args:
                stack.append(active_font)
                continue
            if operator == b"Q" and not args and stack:
                active_font = stack.pop()
                continue
            if operator == b"gs" and kinds == ["name"]:
                state = FontUsageScan._resource(resources, "ExtGState", args[0][1])
                if state.get("SMask") not in (None, "None"):
                    raise IncompleteContentScan("Soft mask content not scanned")
                selection = FontUsageScan._resolve(state.get("Font"))
                if selection is not None:
                    if not isinstance(selection, list) or len(selection) != 2:
                        raise IncompleteContentScan("Invalid graphics-state font")
                    active_font = FontUsageScan._resolve(selection[0])
                    if not isinstance(active_font, dict):
                        raise IncompleteContentScan("Unresolved graphics-state font")
                continue
            if operator == b"Do" and kinds == ["name"]:
                obj = FontUsageScan._resource(resources, "XObject", args[0][1])
                if isinstance(obj, stream) and obj.get("Subtype") == "Image":
                    continue
                local = FontUsageScan._resolve(obj.get("Resources"))
                if (
                    not isinstance(obj, stream)
                    or obj.get("Subtype") != "Form"
                    or not isinstance(local, dict)
                    or "Ref" in obj
                    or id(obj) in forms
                    or len(forms) >= 32
                ):
                    raise IncompleteContentScan("Unscanned Form XObject")
                key = (id(obj), id(active_font))
                if key not in visited_forms:
                    FontUsageScan._scan(
                        active_font=active_font,
                        budget=budget,
                        content=FontUsageScan._decode(obj),
                        forms=forms + (id(obj),),
                        resources=local,
                        used=used,
                        visited_forms=visited_forms,
                    )
                    visited_forms.add(key)
                continue
            if not FontUsageScan._shows_text(args=args, operator=operator):
                continue
            if active_font is None:
                raise IncompleteContentScan("Text shown without a resolved font")
            if active_font.get("Subtype") == "Type3":
                raise IncompleteContentScan("Type 3 glyph procedures not scanned")
            used.setdefault(id(active_font), active_font)

        if stack:
            raise IncompleteContentScan("Unbalanced graphics state")

    @staticmethod
    def _shows_text(args: list, operator: bytes) -> bool:
        kinds = [kind for kind, _ in args]
        if operator in (b"Tj", b"'") and kinds == ["string"]:
            return bool(args[0][1])
        if operator == b'"' and kinds == ["number", "number", "string"]:
            return bool(args[2][1])
        if operator == b"TJ" and kinds == ["array"]:
            if any(kind not in ("number", "string") for kind, _ in args[0][1]):
                raise IncompleteContentScan("Invalid TJ array")
            return any(kind == "string" and value for kind, value in args[0][1])
        # Do not mistake payload bytes in an inline image for text operators.
        raise IncompleteContentScan(f"Unsupported operator or operands: {operator!r}")

    #
    # PUBLIC
    #

    @staticmethod
    def get_fonts_by_page(document: Document) -> typing.Dict[int, typing.List[dict]]:
        """Return font dictionaries by zero-based page, in first-use order.

        Include blank pages with an empty list. A font mentioned only in
        /Resources or selected by Tf without showing text is not counted.
        Raise IncompleteContentScan rather than return an incomplete map.
        """
        resolve = FontUsageScan._resolve
        trailer = resolve(document.get("Trailer", {}))
        if not isinstance(trailer, dict):
            raise IncompleteContentScan("Invalid trailer")
        catalog = resolve(trailer.get("Root", {}))
        if not isinstance(catalog, dict):
            raise IncompleteContentScan("Invalid catalog")
        root = resolve(catalog.get("Pages"))
        result: typing.Dict[int, typing.List[dict]] = {}
        if root is None:
            return result
        if catalog.get("AcroForm"):
            raise IncompleteContentScan("Interactive form appearances not scanned")

        pending: typing.List[typing.Tuple[typing.Any, dict]] = [(root, {})]
        seen: typing.Set[int] = set()
        while pending:
            node, inherited = pending.pop()
            node = resolve(node)
            if not isinstance(node, dict) or id(node) in seen:
                raise IncompleteContentScan("Invalid or cyclic page tree")
            seen.add(id(node))
            resources = resolve(node.get("Resources", inherited))
            if node.get("Type") == "Pages":
                kids = resolve(node.get("Kids"))
                if not isinstance(kids, list):
                    raise IncompleteContentScan("Invalid page-tree children")
                pending.extend((child, resources) for child in reversed(kids))
                continue

            page_number = len(result)
            if node.get("Type") != "Page" or node.get("Annots"):
                raise IncompleteContentScan(
                    f"Page {page_number}: unsupported page or annotation appearance"
                )
            used: typing.Dict[int, dict] = {}
            contents = resolve(node.get("Contents"))
            if contents is not None:
                parts = contents if isinstance(contents, list) else [contents]
                decoded: typing.List[bytes] = []
                size = 0
                try:
                    for part in parts:
                        data = FontUsageScan._decode(part)
                        if (
                            decoded
                            and decoded[-1]
                            and not decoded[-1].endswith((b"\r", b"\n"))
                        ):
                            raise IncompleteContentScan(
                                "Ambiguous content-stream boundary"
                            )
                        size += len(data)
                        if size > __MAX_CONTENT_BYTES:
                            raise IncompleteContentScan(
                                "Page content scan budget exceeded"
                            )
                        decoded.append(data)
                    FontUsageScan._scan(
                        active_font=None,
                        budget=[__MAX_CONTENT_BYTES],
                        content=b"".join(decoded),
                        forms=(),
                        resources=resources,
                        used=used,
                        visited_forms=set(),
                    )
                except (TypeError, ValueError) as exc:
                    raise IncompleteContentScan(f"Page {page_number}: {exc}") from exc
            result[page_number] = list(used.values())
        return result

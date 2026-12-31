#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read PDF dictionaries and convert recognized object types."""

from __future__ import annotations

import typing

from borb.pdf.primitives import name, reference
from borb.pdf.visitor.read.read_visitor import ReadVisitor

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import PDFType


class DictVisitor(ReadVisitor):
    """Read PDF dictionaries and convert recognized object types."""

    __DICT_CLOSE_BRACKETS = b">>"
    __DICT_OPEN_BRACKETS = b"<<"
    __SPACE = b" "

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __convert_to_font_courier(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "Courier":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("Courier")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_font_courier_bold(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "Courier-Bold":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("Courier-Bold")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_font_courier_bold_italic(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "Courier-BoldOblique":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("Courier-BoldOblique")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_font_courier_italic(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "Courier-Oblique":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("Courier-Oblique")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_font_helvetica(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "Helvetica":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("Helvetica")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_font_helvetica_bold(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "Helvetica-Bold":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("Helvetica-Bold")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_font_helvetica_bold_italic(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "Helvetica-BoldOblique":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("Helvetica-BoldOblique")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_font_helvetica_italic(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "Helvetica-Oblique":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("Helvetica-Oblique")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_font_symbol(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "Symbol":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("Symbol")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_font_times(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "Times-Roman":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("Times-Roman")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_font_times_bold(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "Times-Bold":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("Times-Bold")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_font_times_bold_italic(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "Times-BoldItalic":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("Times-BoldItalic")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_font_times_italic(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "Times-Italic":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("Times-Italic")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_font_zapfdingbats(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("BaseFont", None) != "ZapfDingbats":
            return d
        from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts

        retval: Font = Standard14Fonts.get("ZapfDingbats")  # type: ignore[assignment]
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_page(d: dict) -> dict:
        if isinstance(d, dict) and "Type" in d and d["Type"] == "Page":
            from borb.pdf.page import Page

            retval = Page()
            for k, v in d.items():
                retval[k] = v
            return retval
        return d

    @staticmethod
    def __convert_to_true_type_font(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if isinstance(d, Font):
            return d
        if not isinstance(d, dict):
            return d
        if d.get("Type", None) != "Font":
            return d
        if d.get("Subtype", None) != "TrueType":
            return d
        from borb.pdf.font.simple_font.true_type.true_type_font import TrueTypeFont

        retval: Font = TrueTypeFont()
        for k, v in d.items():
            retval[k] = v
        return retval

    @staticmethod
    def __convert_to_type_0_font(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if (
            isinstance(d, dict)
            and not isinstance(d, Font)
            and "Type" in d
            and d["Type"] == "Font"
            and "Subtype" in d
            and d["Subtype"] == "Type0"
        ):
            from borb.pdf.font.composite_font.composite_font import CompositeFont

            retval = CompositeFont()
            for k, v in d.items():
                retval[k] = v
            return retval
        return d

    @staticmethod
    def __convert_to_type_1_font(d: dict) -> dict:
        from borb.pdf.font.font import Font

        if (
            isinstance(d, dict)
            and not isinstance(d, Font)
            and "Type" in d
            and d["Type"] == "Font"
            and "Subtype" in d
            and d["Subtype"] == "Type1"
        ):
            from borb.pdf.font.simple_font.type_1_font import Type1Font

            retval = Type1Font()
            for k, v in d.items():
                retval[k] = v
            return retval
        return d

    @staticmethod
    def __convert_to_type_3_font(d: dict) -> dict:
        """Preserve a Type 3 font dictionary as a simple font."""
        from borb.pdf.font.font import Font

        if not isinstance(d, dict):
            return d
        if isinstance(d, Font):
            return d
        if d.get("Type") != "Font":
            return d
        if d.get("Subtype") != "Type3":
            return d

        from borb.pdf.font.simple_font.type_3_font import Type3Font

        retval = Type3Font()
        retval.update(d)
        return retval

    def __convert_to_unicode_to_cmap_in_font(self, f: dict) -> dict:
        """Replace a raw ToUnicode stream with its parsed CMap object when possible."""
        from borb.pdf.font.cmap import CMap
        from borb.pdf.font.font import Font
        from borb.pdf.primitives import stream
        from borb.pdf.visitor.read.facade.document_level_facade_visitor import (
            DocumentLevelFacadeVisitor,
        )

        if not isinstance(f, Font):
            return f
        original = f.get("ToUnicode")
        # Only a stream can hold the original ToUnicode data.
        if not isinstance(original, stream):
            return f

        # A previously converted CMap does not need replacing again.
        if isinstance(original, CMap):
            return f
        try:
            cmap = CMap(original)
        except Exception:
            return f

        # CMap is a new object. Keep the existing xref entry pointing to it so
        # other fonts sharing the stream resolve to the same CMap and the
        # writer can emit an indirect reference instead of an inline stream.
        root = self.get_root()
        if isinstance(root, DocumentLevelFacadeVisitor):
            root.replace_xref_target(original=original, replacement=cmap)
        f["ToUnicode"] = cmap
        return f

    @staticmethod
    def __reinterpret_text_string(
        value: PDFType, preserve_legacy_writer: bool = True
    ) -> PDFType:
        from borb.pdf.font.common_font_encondings import CommonFontEncodings
        from borb.pdf.primitives import hexstr, reference

        # IF the value is an indirect object that has already been resolved
        # THEN use its value
        original = value
        resolved: typing.Optional[PDFType] = value
        if isinstance(value, reference):
            resolved = value.get_referenced_object()

        # IF the value is a string
        # THEN recover the bytes of that string
        if isinstance(resolved, hexstr):
            data = resolved.to_bytes()
        elif type(resolved) is str:
            try:
                data = resolved.encode("latin-1")
            except UnicodeEncodeError:
                return original
        else:
            return original

        # IF the bytes indicate a Unicode encoding
        # THEN interpret the bytes using that encoding
        # ELSE use PDFDocEncoding
        mapping = CommonFontEncodings.PDF_DOC_ENCODING_CHARACTER_CODE_TO_UNICODE
        try:
            if data.startswith(b"\xfe\xff"):
                text = data[2:].decode("utf-16-be")
            elif data.startswith(b"\xff\xfe"):
                text = data[2:].decode("utf-16-le")
            elif data.startswith(b"\xef\xbb\xbf"):
                text = data[3:].decode("utf-8")
            elif not preserve_legacy_writer or b"\x00" not in data:
                text = "".join(mapping[b] for b in data)
            else:
                return original
        except (KeyError, UnicodeDecodeError):
            return original if preserve_legacy_writer else hexstr(data.hex())

        if not preserve_legacy_writer:
            return text

        # IF the current Latin-1 writer would change the meaning of this text
        # THEN preserve its original representation until the writer is fixed
        try:
            legacy = text.encode("latin-1")
        except UnicodeEncodeError:
            return text
        if (
            legacy.startswith((b"\xfe\xff", b"\xff\xfe", b"\xef\xbb\xbf"))
            or b"\x00" in legacy
        ):
            return original
        if any(mapping.get(b) != c for b, c in zip(legacy, text)):
            return original
        return text

    @staticmethod
    def _reinterpret_embedded_file_names(tree: PDFType) -> None:
        """Decode attachment names after their name-tree references are resolved."""
        # Only the EmbeddedFiles tree supplies this context. Its other entries,
        # including the embedded stream bytes and the legacy /F, remain untouched.
        todo: typing.List[typing.Any] = [tree]
        seen: typing.Set[int] = set()

        def resolve(value: typing.Any) -> typing.Any:
            if isinstance(value, reference):
                return value.get_referenced_object()
            return value

        while todo:
            node = resolve(todo.pop())
            if not isinstance(node, dict) or id(node) in seen:
                continue
            seen.add(id(node))
            kids = resolve(node.get("Kids"))
            if isinstance(kids, list):
                todo.extend(kids)

            # IF the node is a leaf of the EmbeddedFiles name tree
            # THEN interpret the alternating names, not the file bytes
            pairs = resolve(node.get("Names"))
            if isinstance(pairs, list):
                for i in range(0, len(pairs) - 1, 2):
                    pairs[i] = DictVisitor.__reinterpret_text_string(
                        pairs[i], preserve_legacy_writer=False
                    )

            # IF the node has name-tree limits
            # THEN the two limits are also text strings
            limits = resolve(node.get("Limits"))
            if isinstance(limits, list):
                for i, value in enumerate(limits):
                    limits[i] = DictVisitor.__reinterpret_text_string(
                        value, preserve_legacy_writer=False
                    )

    @staticmethod
    def _reinterpret_embedded_file_specification(specification: dict) -> None:
        """Decode the text fields of a file specification with an embedded file."""
        for key in ("UF", "Desc"):
            if key in specification:
                specification[key] = DictVisitor.__reinterpret_text_string(
                    specification[key], preserve_legacy_writer=False
                )

    #
    # PUBLIC
    #

    def visit(
        self, node: typing.Union[int, bytes]
    ) -> typing.Optional[typing.Tuple[PDFType, int]]:
        """Read a PDF dictionary and construct a specialized object when recognized.

        Return the parsed value and next byte offset, or None if not recognized.
        """
        if not isinstance(node, int):
            return None
        if self.get_bytes()[node : node + 2] != DictVisitor.__DICT_OPEN_BRACKETS:
            return None

        retval: typing.Dict[typing.Union[name, str], PDFType] = {}
        i: int = node + 2
        expect_key: bool = True
        previous_key: typing.Optional[name] = None
        while i < len(self.get_bytes()):

            # IF we see __DICT_CLOSE_BRACKETS
            # THEN break
            if self.get_bytes()[i : i + 2] == DictVisitor.__DICT_CLOSE_BRACKETS:
                i += 2
                break

            # IF we see a space
            # THEN skip
            if self.get_bytes()[i : i + 1] == DictVisitor.__SPACE:
                i += 1
                continue

            # IF we see a newline (\n\r)
            # THEN skip
            if self.get_bytes()[i : i + 2] == b"\n\r":
                i += 2
                continue
            if self.get_bytes()[i : i + 2] == b"\r\n":
                i += 2
                continue
            if self.get_bytes()[i : i + 1] == b"\n":
                i += 1
                continue
            if self.get_bytes()[i : i + 1] == b"\r":
                i += 1
                continue

            # read a key
            if expect_key:
                previous_key_and_i = self.go_to_root_visitor_and_visit(i)
                assert previous_key_and_i is not None
                assert isinstance(previous_key_and_i[0], name)
                previous_key, i = previous_key_and_i  # type: ignore[assignment]
                expect_key = False
                continue

            # read a value (could be anything)
            if not expect_key:
                previous_value_and_i = self.go_to_root_visitor_and_visit(i)
                assert previous_value_and_i is not None
                assert previous_key is not None
                previous_value, i = previous_value_and_i
                retval[previous_key] = previous_value
                expect_key = True

        # IF the dictionary is a trailer with an /Info dictionary
        # THEN the following keys of /Info must be re-interpreted
        info = retval.get("Info")
        if "Root" in retval and "Size" in retval and isinstance(info, dict):
            for key in (
                "Title",
                "Author",
                "Subject",
                "Keywords",
                "Creator",
                "Producer",
            ):
                if key in info:
                    info[key] = DictVisitor.__reinterpret_text_string(info[key])

        # IF the dictionary is an annotation dictionary
        # THEN the following keys must be re-interpreted
        if retval.get("Type") == "Annot":
            for key in ("Contents", "T", "Subj", "NM"):
                if key in retval:
                    retval[key] = DictVisitor.__reinterpret_text_string(retval[key])

        # IF the dictionary is a file specification dictionary
        # THEN the following keys must be re-interpreted
        if retval.get("Type") == "Filespec" and "EF" not in retval:
            for key in ("UF", "Desc"):
                if key in retval:
                    retval[key] = DictVisitor.__reinterpret_text_string(retval[key])

        # IF the dictionary is a structure element dictionary
        # THEN the following keys must be re-interpreted
        if retval.get("Type") == "StructElem" or (
            "Type" not in retval
            and isinstance(retval.get("S"), name)
            and isinstance(retval.get("P"), (dict, reference))
            and "K" in retval
        ):
            for key in ("Alt", "ActualText", "T", "Lang"):
                if key in retval:
                    retval[key] = DictVisitor.__reinterpret_text_string(retval[key])

        # IF the dictionary is an outline item dictionary
        # THEN the following keys must be re-interpreted
        if (
            "Type" not in retval
            and "Title" in retval
            and isinstance(retval.get("Parent"), (dict, reference))
            and any(
                key in retval for key in ("Dest", "A", "First", "Last", "Next", "Prev")
            )
        ):
            retval["Title"] = DictVisitor.__reinterpret_text_string(retval["Title"])

        # IF the dictionary is an optional content group dictionary
        # THEN the following keys must be re-interpreted
        if retval.get("Type") == "OCG" and "Name" in retval:
            retval["Name"] = DictVisitor.__reinterpret_text_string(retval["Name"])

        # IF the dictionary is a form field dictionary
        # THEN the following keys must be re-interpreted
        if (
            retval.get("FT") in ("Btn", "Tx", "Ch", "Sig")
            or retval.get("Subtype") == "Widget"
            or ("Type" not in retval and "T" in retval and "Kids" in retval)
        ):
            for key in ("T", "TU", "TM"):
                if key in retval:
                    retval[key] = DictVisitor.__reinterpret_text_string(retval[key])

        # IF the dictionary is a widget annotation
        # THEN the following keys of /MK must be re-interpreted
        if retval.get("Subtype") == "Widget":
            mk = retval.get("MK")
            if isinstance(mk, reference):
                mk = mk.get_referenced_object()
            if isinstance(mk, dict):
                for key in ("CA", "RC", "AC"):
                    if key in mk:
                        mk[key] = DictVisitor.__reinterpret_text_string(mk[key])

        # Type 3 fonts must be classified before matching standard font names.
        retval = DictVisitor.__convert_to_type_3_font(retval)

        # /font/courier
        retval = DictVisitor.__convert_to_font_courier(retval)
        retval = DictVisitor.__convert_to_font_courier_bold(retval)
        retval = DictVisitor.__convert_to_font_courier_bold_italic(retval)
        retval = DictVisitor.__convert_to_font_courier_italic(retval)

        # /font/helvetica
        retval = DictVisitor.__convert_to_font_helvetica(retval)
        retval = DictVisitor.__convert_to_font_helvetica_bold(retval)
        retval = DictVisitor.__convert_to_font_helvetica_bold_italic(retval)
        retval = DictVisitor.__convert_to_font_helvetica_italic(retval)

        # /font/symbol
        retval = DictVisitor.__convert_to_font_symbol(retval)

        # /font/times
        retval = DictVisitor.__convert_to_font_times(retval)
        retval = DictVisitor.__convert_to_font_times_bold(retval)
        retval = DictVisitor.__convert_to_font_times_bold_italic(retval)
        retval = DictVisitor.__convert_to_font_times_italic(retval)

        # /font/zapfdingbats
        retval = DictVisitor.__convert_to_font_zapfdingbats(retval)

        # /font/TrueTypeFont
        retval = DictVisitor.__convert_to_true_type_font(retval)

        # Type0Font
        retval = DictVisitor.__convert_to_type_0_font(retval)

        # Type1Font
        retval = DictVisitor.__convert_to_type_1_font(retval)
        retval = self.__convert_to_unicode_to_cmap_in_font(retval)

        # page
        retval = DictVisitor.__convert_to_page(retval)

        # return
        return retval, i

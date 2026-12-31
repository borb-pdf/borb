import unittest

from borb.pdf.font.common_font_encondings import CommonFontEncodings


class TestPDFDocEncoding(unittest.TestCase):

    def test_pdf_doc_encoding(self) -> None:
        mapping = CommonFontEncodings.PDF_DOC_ENCODING_CHARACTER_CODE_TO_UNICODE
        self.assertEqual(set(mapping), set(range(256)) - {0x7F, 0x9F, 0xAD})
        self.assertEqual(mapping[0x16], "\x16")
        self.assertEqual(mapping[0x18], "˘")
        self.assertEqual(mapping[0x20], " ")
        self.assertEqual(mapping[0x41], "A")
        self.assertEqual(mapping[0x80], "•")
        self.assertEqual(mapping[0x8A], "−")
        self.assertEqual(mapping[0x93], "ﬁ")
        self.assertEqual(mapping[0x9E], "ž")
        self.assertEqual(mapping[0xA0], "€")
        self.assertEqual(mapping[0xE9], "é")

    def test_pdf_doc_encoding_inverse(self) -> None:
        mapping = CommonFontEncodings.PDF_DOC_ENCODING_CHARACTER_CODE_TO_UNICODE
        inverse = CommonFontEncodings.PDF_DOC_ENCODING_UNICODE_TO_CHARACTER_CODE
        self.assertEqual(len(inverse), len(mapping))
        for code, char in mapping.items():
            self.assertEqual(inverse[char], code)
        self.assertNotIn("\u00a0", inverse)
        self.assertNotIn("\u00ad", inverse)
        self.assertEqual(inverse["€"], 0xA0)

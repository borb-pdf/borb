# PDF fonts

The `borb.pdf.font` package represents PDF fonts, maps character codes to
Unicode text, and measures text using font metrics.

## Class hierarchy

This diagram shows the Python classes in borb, not every font type in the
PDF specification. A `CompositeFont` uses a descendant font for its metrics;
`CIDType0Font` is a descendant font, not a subclass of `CompositeFont`.

```mermaid
classDiagram
    Font <|-- SimpleFont
    SimpleFont <|-- Type1Font
    Type1Font <|-- StandardType1Font
    SimpleFont <|-- TrueTypeFont
    Font <|-- CompositeFont
    Font <|-- CIDType0Font
    CompositeFont --> CIDType0Font : uses for metrics
```

## Decode text

[Content-stream operators](../toolkit/source/operator/operator_Tj.py) read
text operands using the selected font. [`Font.get_character()`](font.py)
maps a character code to Unicode:

1. Use the font's `/ToUnicode` CMap when it is present.
2. Otherwise, for a simple font with a supported encoding, map the code to a
   glyph name. Entries in `/Differences` override entries in the base
   encoding. Use the Adobe Glyph List to map the resulting name to Unicode.
3. Return the Unicode replacement character (U+FFFD) if no mapping is
   available. The composite-font fallback without `/ToUnicode` is not
   implemented here.

`Font.get_character_code()` performs the reverse lookup and returns `-1` for
unmapped text. Character codes, Unicode text, and glyph IDs are not
interchangeable.

## Use and subset fonts

Use [`Standard14Fonts`](simple_font/standard_14_fonts.py) for the standard
PDF fonts, or [`TrueTypeFont.from_file()`](simple_font/true_type/true_type_font.py)
to load a local `.ttf` file. Install the `text` extra to load TrueType fonts
from files.

Pass `subset_fonts=True` to `PDF.write()` to reduce eligible embedded
TrueType font programs in a new document. Subsetting is off by default.
The [subsetting code](subsetting/true_type_font_subsetter.py) works from the
glyph IDs used in the PDF, not the extracted Unicode text.

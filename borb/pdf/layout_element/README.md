# PDF layout elements

The `borb.pdf.layout_element` package contains the objects used to add
text, images, shapes, tables, annotations, and form fields to a page.
[`LayoutElement`](layout_element.py) defines how an element reports its size
and paints into the available space. A page layout can position elements for
you, or you can call `paint()` directly.

## Element families

| Family | Examples |
| --- | --- |
| Text and lists | `Paragraph`, `Heading`, `OrderedList`, `UnorderedList` |
| Images and graphics | `Image`, `Chart`, `Barcode`, `Shape`, `Map` |
| Tables and layout aids | `FixedColumnWidthTable`, `FlexibleColumnWidthTable`, `HorizontalBreak` |
| Annotations | `LinkAnnotation`, `HighlightAnnotation`, `InkAnnotation` |
| Form fields | `TextBox`, `CheckBox`, `RadioButton`, `DropDownList` |

## Class hierarchy

The diagram shows selected classes and their direct Python base classes.

```mermaid
classDiagram
    HeterogeneousParagraph --|> LayoutElement
    HomogeneousParagraph --|> HeterogeneousParagraph
    Paragraph --|> HomogeneousParagraph
    MarkdownParagraph --|> HeterogeneousParagraph
    Heading --|> Paragraph
    List --|> LayoutElement
    UnorderedList --|> List
    OrderedList --|> List
    ABCOrderedList --|> OrderedList
    RomanNumeralOrderedList --|> OrderedList
    Image --|> LayoutElement
    Avatar --|> Image
    Barcode --|> Image
    Chart --|> Image
    Equation --|> Image
    OpenAIImage --|> Image
    QRCode --|> Image
    Screenshot --|> Image
    Unsplash --|> Image
    Watermark --|> LayoutElement
    Shape --|> LayoutElement
    Map --|> Shape
    MapOfEurope --|> Map
    MapOfTheWorld --|> Map
    MapOfAsia --|> Map
    MapOfAfrica --|> Map
    MapOfSouthAmerica --|> Map
    MapOfNorthAmerica --|> Map
    MapOfOceania --|> Map
    MapOfTheUnitedStatesOfAmerica --|> Map
    MapOfTheContiguousUnitedStatesOfAmerica --|> Map
    ProgressBar --|> LayoutElement
    ProgressSquare --|> ProgressBar
    Table --|> LayoutElement
    FixedColumnWidthTable --|> Table
    FlexibleColumnWidthTable --|> FixedColumnWidthTable
    HorizontalBreak --|> LayoutElement
    Annotation --|> LayoutElement
    LineAnnotation --|> Annotation
    LinkAnnotation --|> Annotation
    TextAnnotation --|> Annotation
    SquigglyAnnotation --|> Annotation
    PolygonAnnotation --|> Annotation
    HighlightAnnotation --|> Annotation
    StrikeOutAnnotation --|> Annotation
    SquareAnnotation --|> Annotation
    FreeTextAnnotation --|> Annotation
    InkAnnotation --|> Annotation
    CircleAnnotation --|> Annotation
    PolyLineAnnotation --|> Annotation
    RubberStampAnnotation --|> Annotation
    RemoteGoToAnnotation --|> Annotation
    FormField --|> LayoutElement
    TextArea --|> FormField
    RadioButton --|> FormField
    DropDownList --|> FormField
    CountryDropDownList --|> DropDownList
    GenderDropDownList --|> DropDownList
    Button --|> FormField
    JavascriptButton --|> Button
    TextBox --|> FormField
    CheckBox --|> FormField
```

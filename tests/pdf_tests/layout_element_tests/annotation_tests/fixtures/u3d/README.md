# U3D test fixture

`box.u3d` is an unmodified scene from
[Intel's Universal 3D Sample Software](https://github.com/ningfei/u3d/blob/5c141d9f0d366357e2b7cf93af2eade284a334be/Samples/TestScenes/box.u3d).
Copyright © 1999–2006 Intel Corporation. See [LICENSE](LICENSE) for the Apache
License 2.0 terms that apply to this fixture.

## Try it in a PDF viewer

From the repository root, save an image as `poster.png` and run the code below
with Pillow installed. Use a 4:3 image to avoid stretching it.

```python
from pathlib import Path

from borb.pdf import Document, Page, PDF, SingleColumnLayout, ThreeDAnnotation

document = Document()
page = Page()
document.append_page(page)
SingleColumnLayout(page=page).append_layout_element(
    ThreeDAnnotation(
        model=Path(
            "tests/pdf_tests/layout_element_tests/annotation_tests/fixtures/u3d/box.u3d"
        ),
        poster=Path("poster.png"),
        contents="A 3D box. Click to activate in a supported viewer.",
        size=(240, 180),
    )
)
PDF.write(what=document, where_to=Path("three_d_annotation.pdf"))
```

Open the file in desktop Acrobat Reader. For a trusted file, allow 3D content
if the viewer prompts you, then click the poster and try rotating the model.
A viewer that draws annotation appearances but cannot play 3D will still show
the poster. The feature embeds U3D only; it does not convert other model formats.

## Put the borb logo in the center of an A4 page

`borb-logo.u3d` is a fully rounded 3D mascot based on the repository's
[borb logo SVG](../../../../../../logo/borb_square.svg). The poster is a
three-quarter render of the same model, with sculpted wings, tail, and feet. Both are checked in so the test
does not need Blender, an asset converter, or network access.

Run this example from the repository root:

```python
from pathlib import Path

from borb.pdf import Document, Page, PageSize, PDF, ThreeDAnnotation

assets = Path("tests/pdf_tests/layout_element_tests/annotation_tests/fixtures/u3d")
width, height = PageSize.A4_PORTRAIT
logo_width, logo_height = 321, 320
left, bottom = (width - logo_width) // 2, (height - logo_height) // 2

document = Document()
page = Page(height_in_points=height, width_in_points=width)
document.append_page(page)
ThreeDAnnotation(
    model=assets / "borb-logo.u3d",
    poster=assets / "borb-logo-poster.png",
    contents="The borb logo in 3D.",
    size=(logo_width, logo_height),
).paint(available_space=(left, bottom, logo_width, logo_height), page=page)

PDF.write(what=document, where_to=Path("borb-logo-3d.pdf"))
```

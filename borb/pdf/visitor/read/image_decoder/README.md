# PDF image decoding

The `borb.pdf.visitor.read.image_decoder` package converts PDF image streams
into Pillow images. The caller supplies a stream containing the encoded bytes
and the image dictionary. No page, event or graphics state is needed.

## Decode an image stream

```python
from borb.pdf.visitor.read.image_decoder.decode_image_stream import decode_image_stream

image = decode_image_stream(stream_to_decode=image_stream)
```

Every decoder exposes a static `decode(source: stream)` method. It returns a
new RGBA image when it handles the supplied variant, or `None` if the variant
does not apply. If the decoder encounters an `OSError`, `ValueError` or
`zlib.error`, the dispatcher tries the next decoder. If none succeeds, it raises
`PIL.UnidentifiedImageError`.

Each strategy checks its own image dictionary and handles its own format.
No decoder inherits from, calls or modifies another decoder. Reusable
low-level operations such as unpacking sample rows, evaluating PDF tint
functions, converting color components and decoding CCITT bitmap data for
explicit masks are not decoding strategies.

```mermaid
flowchart TD
    EVENT["ImageEvent"] --> STREAM["Image stream in the original resource scope"]
    STREAM --> DISPATCH["decode_image_stream"]
    DISPATCH --> NEXT{"Any decoders left?"}
    NEXT -->|No| ERROR["Raise UnidentifiedImageError"]
    NEXT -->|Yes| TRY["Call the next decoder"]
    TRY --> MATCH{"Did the decoder return an image?"}
    MATCH -->|Yes| RGBA["Return a new Pillow RGBA image"]
    MATCH -->|No or handled decode error| NEXT
```

## Decoder order and supported image types

The order reflects the observed frequency and rejection cost of the different
image types in the first 500 eligible first-page corpus PDFs. The specialized
sample and palette decoders must remain ahead of their more general fallbacks.

The behavior-preserving decoder refactor was profiled against corpus commit `ca8414cb` (the first 500 sorted PDFs after
the exclusions in `CorpusTestCase`) recorded 7,488 image events, including
events emitted on pages that later failed traversal. The old order required
65,711 decoder calls; the new order requires 32,018, a reduction of 51.3%.
At that stage, all 7,488 decoded RGBA images had identical dimensions and pixel hashes.
Of those events, 5,871 (78.4%) are handled by the first four decoders.
The same 492 pages complete successfully; the other eight fail upstream.

Numbers in the fixture column refer to filenames in
[`borb-pdf-corpus/first-page-pdf`](https://github.com/borb-pdf/borb-pdf-corpus/tree/master/first-page-pdf).
A fixture can contain several image types; only the relevant type is listed.
A blank fixture column indicates a variant covered by a unit test.

| Decoder | Image type | Corpus fixtures |
| --- | --- | --- |
| [FlateStencilDecoder](flate_stencil_decoder.py) | Raw or Flate stencil | 0418 |
| [FlateICCRGBImageDecoder](flate_icc_rgb_image_decoder.py) | Unmasked eight-bit Flate ICCBased RGB, converted using its embedded profile | 0116 |
| [PNGPredictorImageDecoder](png_predictor_image_decoder.py) | Eight-bit Flate with PNG Predictor 15 in the color stream, soft mask or both | 0026, 0062, 0115, 0120, 0141 |
| [JPEGImageDecoder](jpeg_image_decoder.py) | DCT samples mapped through the PDF color space, Decode array, and supported masks | 0099, 0171, 0227, 0255 |
| [StandaloneImageDecoder](standalone_image_decoder.py) | Standalone image recognized by Pillow, including JPEG without PDF metadata | 0021, 0063 |
| [IndexedCMYKImageDecoder](indexed_cmyk_image_decoder.py) | Eight-bit Indexed DeviceCMYK palette without a mask | 0017 |
| [FlateBlackMatteImageDecoder](flate_black_matte_image_decoder.py) | Eight-bit Flate RGB with a same-size soft mask and a black matte | 0024, 0038, 0072, 0142 |
| [FlateImageDecoder](flate_image_decoder.py) | Plain eight-bit Flate device-color samples without a mask or predictor | 0037, 0031 |
| [FlateSoftMaskImageDecoder](flate_soft_mask_image_decoder.py) | Plain eight-bit Flate device-color samples with a same-size eight-bit DeviceGray soft mask | 0021 |
| [ExtendedSampleImageDecoder](extended_sample_image_decoder.py) | Raw or Flate samples up to 16 bits, with supported predictors, color spaces and masks | 0384 |
| [IndexedRGBSoftMaskImageDecoder](indexed_rgb_soft_mask_image_decoder.py) | One-bit Indexed RGB with a one-bit DeviceGray soft mask | 0044, 0050, 0083, 0109 |
| [IndexedRGBImageDecoder](indexed_rgb_image_decoder.py) | Eight-bit Indexed DeviceRGB palette without a mask or predictor | 0107 |
| [IndexedRGBColorKeyImageDecoder](indexed_rgb_color_key_image_decoder.py) | Packed Indexed RGB with a color-key mask | 0063 |
| [ExtendedIndexedImageDecoder](extended_indexed_image_decoder.py) | Packed Indexed samples in supported device, ICCBased, CalRGB or spot color spaces with supported masks | 0153, 0279 |
| [CCITTGroup4ImageDecoder](ccitt_group4_image_decoder.py) | Unmasked, one-bit CCITT Group 4 grayscale image | 0013 |
| [CCITTGroup4StencilDecoder](ccitt_group4_stencil_decoder.py) | CCITT Group 4 stencil, including byte-aligned scanlines | 0267 |
| [RepairedJPXImageDecoder](repaired_jpx_image_decoder.py) | JPEG 2000 with a consistent off-by-one tile-part count | 0490 |
| [CalRGBJPEGImageDecoder](cal_rgb_jpeg_image_decoder.py) | ASCII85-wrapped CalRGB JPEG | |
| [FlateWrappedJPEGImageDecoder](flate_wrapped_jpeg_image_decoder.py) | RGB JPEG inside a Flate stream | 0073 |

Pillow remains an optional dependency. Install `borb[image]` to decode images.
Group 4 requires TIFF decoding in the Pillow build; ICC conversion requires
ImageCms; JPEG 2000 requires JPEG 2000 support.

The table covers the listed combinations only, not arbitrary filter chains or
all possible color spaces and masks. Stencils are returned as black pixels
with coverage represented by alpha. Page placement, clipping and graphics-state
compositing are the responsibility of the caller.

## JPEG color and transparency

JPEG bytes alone do not describe the colors painted by a PDF. The DCT decoder
honors the PDF image dictionary before returning RGBA pixels:

- A JPEG's Adobe APP14 color transform takes precedence over DCTDecode's
  ColorTransform parameter. Without that marker, PDF specifies the default
  transform according to the number of components (see
  [PDF Reference 1.7, Table 3.11](https://opensource.adobe.com/dc-acrobat-sdk-docs/pdfstandards/pdfreference1.7old.pdf#page=85)).
- Pillow applies Adobe CMYK polarity to four-component JPEGs. The decoder
  restores PDF component samples before applying the Decode array.
- Device, supported ICCBased and calibrated colors, and supported Separation
  and DeviceN tint functions are converted to RGBA. Type 2 exponential
  interpolation functions are supported alongside sampled and calculator
  tint functions.
- Color-key masks compare raw samples. Explicit stencil masks and grayscale
  soft masks supply alpha; differently sized soft masks are resampled.
  Soft-mask Matte values are used to undo preblending before color conversion.

The original encoded JPEG bytes remain unchanged. The standalone decoder
is still the fallback for unsupported PDF-specific JPEG variants. Wrapped
JPEG streams retain their separate decoders.

On the same 500 corpus PDFs, this decoder handled all 919 single-DCT image
events. The decoded pixels changed in 561 JPEG images across 83 PDFs; all
non-JPEG image hashes and all 500 page outcomes remained unchanged.
The nine Separation/Black JPEGs in 0255.pdf matched the RGB pixels
independently extracted by Poppler exactly.

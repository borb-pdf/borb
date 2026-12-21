# Encrypted PDF test fixtures

These files exercise the Standard security handlers in the PDF reader.
The tests use the fixtures directly and do not require qpdf or another
PDF library.

## Fixture coverage

- The AES-256 revision 6 and AES-128 fixtures were generated with qpdf.
  The AES-256 table file uses literal octal escapes in its encrypted
  title. The cross-reference stream file stores the information dictionary
  in an object stream and leaves XMP metadata unencrypted.
- The other synthetic fixtures cover RC4 (revisions 2–4), AES-256
  (revision 5), and a document that uses RC4 for strings and AES-128
  (the `AESV2` crypt filter) for streams. Their expected page content is
  the same blue rectangle.

## Test passwords

The user password is `read-secret` unless noted below. The owner password
is `owner-secret` for all fixtures.

| File | User password |
| --- | --- |
| `aes256-empty-password.pdf` | Empty password |
| `mixed-r4.pdf` | `café€` (PDFDocEncoding) |

The mixed-filter fixture also leaves XMP metadata unencrypted.

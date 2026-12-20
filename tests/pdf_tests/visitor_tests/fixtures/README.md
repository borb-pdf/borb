The AES-256 revision 6 and AES-128 fixtures were generated with qpdf.
The tests do not depend on qpdf or any other PDF library. The revision 6
table fixture uses literal octal escapes in its encrypted title. Its
cross-reference stream counterpart stores the information dictionary in an
object stream and leaves XMP metadata unencrypted.

The other synthetic fixtures cover RC4 (R2–R4), AES-256 (R5), and a document
that selects RC4 for strings and AESV2 for streams. Their expected plaintext
is the same blue rectangle used in the earlier fixtures.

The user password is `read-secret` (empty for the empty-password fixture).
The exception is `mixed-r4.pdf`, which uses the PDFDocEncoding password
`café€` and leaves metadata unencrypted. The owner password is `owner-secret`
for all fixtures.

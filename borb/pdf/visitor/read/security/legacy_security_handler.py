#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Authenticate revision 2–4 PDFs and dispatch their object crypt filters."""

import hashlib
import hmac
import typing

from borb.pdf.primitives import hexstr
from borb.pdf.visitor.read.security.aes128_security_handler import AES128SecurityHandler
from borb.pdf.visitor.read.security.rc4_security_handler import RC4SecurityHandler
from borb.pdf.visitor.read.security.security_handler import SecurityHandler


class LegacySecurityHandler(SecurityHandler):
    """Use the Standard Security Handler for legacy AESV2 and RC4 PDFs."""

    __PADDING = bytes.fromhex(
        "28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E802F0CA9FE6453697A"
    )

    #
    # CONSTRUCTOR
    #

    def __init__(
        self, encryption: dict, file_ids: typing.Any, password: typing.Union[str, bytes]
    ) -> None:
        """Authenticate and store the file key for a legacy encrypted PDF."""
        self.__revision = encryption["R"]
        bits = encryption.get("Length", 128 if self.__revision == 4 else 40)
        if self.__revision == 2:
            bits = 40
        # The key length must be an integer in bits.
        if type(bits) is not int:
            raise ValueError("Invalid legacy PDF encryption key length.")

        # Legacy encryption supports keys from 40 to 128 bits.
        if not 40 <= bits <= 128:
            raise ValueError("Invalid legacy PDF encryption key length.")

        # The key must contain a whole number of bytes.
        if bits % 8:
            raise ValueError("Invalid legacy PDF encryption key length.")
        self.__key_length = bits // 8
        if self.__revision < 4:
            # V=1 and V=2 use RC4 for every encrypted object, with no CF entries.
            encryption = dict(
                encryption,
                CF={"Legacy": {"CFM": "V2"}},
                EFF="Legacy",
                EncryptMetadata=True,
                StmF="Legacy",
                StrF="Legacy",
            )
        super().__init__(encryption=encryption)
        # The legacy key calculation needs the trailer ID array.
        if not isinstance(file_ids, list):
            raise ValueError("Legacy PDF encryption requires a trailer /ID.")

        # The first file identifier must be present.
        if not file_ids:
            raise ValueError("Legacy PDF encryption requires a trailer /ID.")
        self.__file_id = LegacySecurityHandler.__get_pdf_bytes(
            key="ID", value=file_ids[0]
        )
        self.__owner_entry = LegacySecurityHandler.__get_pdf_bytes(
            key="O", value=encryption.get("O"), length=32
        )
        user_entry = LegacySecurityHandler.__get_pdf_bytes(
            key="U", value=encryption.get("U"), length=32
        )
        perms = encryption.get("P")
        # The permissions field must be an integer, not a boolean.
        if type(perms) is not int:
            raise ValueError("Invalid PDF permissions value.")

        # The PDF permissions value must fit in a signed 32-bit integer.
        if not -(2**31) <= perms < 2**31:
            raise ValueError("Invalid PDF permissions value.")
        self.__permissions = perms.to_bytes(4, "little", signed=True)

        supplied = self.__get_password_bytes(password)
        padded = (supplied + self.__PADDING)[:32]
        key = self.__get_file_key(padded)
        if not self.__matches_user_entry(key, user_entry):
            # The owner credential unwraps the padded user credential in /O.
            key = self.__get_file_key(self.__get_padded_user_password(padded))
            if not self.__matches_user_entry(key, user_entry):
                raise ValueError("The PDF password is missing or incorrect.")
        self.__file_key_bytes = key

    #
    # PRIVATE
    #

    def __get_file_key(self, padded_password: bytes) -> bytes:
        """Derive the legacy file key from the padded user password and encryption entries."""
        # ISO 32000-1 Algorithm 2: derive the file key from the padded credential.
        data = (
            padded_password + self.__owner_entry + self.__permissions + self.__file_id
        )
        if self.__revision == 4 and not self._encrypt_metadata:
            data += b"\xff" * 4
        digest = hashlib.md5(data).digest()
        if self.__revision >= 3:
            for _ in range(50):
                digest = hashlib.md5(digest[: self.__key_length]).digest()
        return digest[: self.__key_length]

    def __get_padded_user_password(self, padded_password: bytes) -> bytes:
        """Recover the padded user password from the owner entry."""
        digest = hashlib.md5(padded_password).digest()
        if self.__revision >= 3:
            for _ in range(50):
                digest = hashlib.md5(digest).digest()
        key = digest[: self.__key_length]
        value = self.__owner_entry
        for round_nr in reversed(range(20 if self.__revision >= 3 else 1)):
            round_key = bytes(item ^ round_nr for item in key)
            value = RC4SecurityHandler.decrypt(data=value, key=round_key)
        return value

    @staticmethod
    def __get_password_bytes(password: typing.Union[str, bytes]) -> bytes:
        """Convert a legacy password to PDFDocEncoding bytes, or retain supplied bytes."""
        if isinstance(password, bytes):
            return password[:32]
        # Annex D PDFDocEncoding differs from Latin-1 at these byte positions.
        accents = "˘ˇˆ˙˝˛˚˜"
        symbols = "•†‡…—–ƒ⁄‹›−‰„“”‘’‚™ﬁﬂŁŒŠŸŽıłœšž"
        mapping = {char: value for value, char in enumerate(accents, 0x18)}
        mapping.update({char: value for value, char in enumerate(symbols, 0x80)})
        mapping["€"] = 0xA0
        result = bytearray()
        for char in password[:32]:
            if char in mapping:
                result.append(mapping[char])
                continue

            # PDFDocEncoding retains these low control codes.
            if ord(char) < 0x18:
                result.append(ord(char))
                continue

            # Printable ASCII maps directly to its byte value.
            if 0x20 <= ord(char) < 0x7F:
                result.append(ord(char))
                continue

            # Most Latin-1 characters above A0 are also unchanged. AD is
            # undefined in PDFDocEncoding and is deliberately excluded.
            if 0xA1 <= ord(char) <= 0xFF and ord(char) != 0xAD:
                result.append(ord(char))
                continue

            raise ValueError("The PDF password is not representable in PDFDocEncoding.")
        return bytes(result)

    @staticmethod
    def __get_pdf_bytes(
        key: str, value: typing.Any, length: typing.Optional[int] = None
    ) -> bytes:
        """Return the bytes of a PDF string, checking its length if given."""
        if isinstance(value, hexstr):
            data = value.to_bytes()
        elif type(value) is str:
            data = value.encode("latin-1")
        else:
            raise ValueError(f"Missing or invalid PDF encryption entry /{key}.")
        if length is not None and len(data) != length:
            raise ValueError(f"Invalid length for PDF encryption entry /{key}.")
        return data

    def __matches_user_entry(self, key: bytes, user_entry: bytes) -> bool:
        """Compare the derived user entry with the stored authentication value."""
        if self.__revision == 2:
            value = RC4SecurityHandler.decrypt(data=self.__PADDING, key=key)
            return hmac.compare_digest(value, user_entry)
        value = hashlib.md5(self.__PADDING + self.__file_id).digest()
        for round_nr in range(20):
            round_key = bytes(item ^ round_nr for item in key)
            value = RC4SecurityHandler.decrypt(data=value, key=round_key)
        return hmac.compare_digest(value, user_entry[:16])

    def _decrypt(
        self, cipher: str, data: bytes, generation_nr: int, object_nr: int
    ) -> bytes:
        """Derive the object-specific key and decrypt using the selected legacy cipher."""
        object_bytes = (object_nr & 0xFFFFFF).to_bytes(3, "little")
        object_bytes += (generation_nr & 0xFFFF).to_bytes(2, "little")
        if cipher == "AESV2":
            if self.__key_length != 16:
                raise ValueError("AESV2 requires a 128-bit file key.")
            object_bytes += b"sAlT"
        key_length = min(self.__key_length + 5, 16)
        key = hashlib.md5(self.__file_key_bytes + object_bytes).digest()[:key_length]
        if cipher == "AESV2":
            return AES128SecurityHandler.decrypt(data=data, key=key)
        return RC4SecurityHandler.decrypt(data=data, key=key)

    def _get_cipher_names(self) -> typing.Tuple[str, ...]:
        """Return the legacy crypt filter algorithms supported by this revision."""
        return ("AESV2", "V2") if self.__revision == 4 else ("V2",)

    #
    # PUBLIC
    #

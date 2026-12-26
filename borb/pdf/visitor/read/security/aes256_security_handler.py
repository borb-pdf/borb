#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Implement AES-256 Standard Security Handler revision 6."""

import hashlib
import hmac
import stringprep
import typing
import unicodedata

from borb.pdf.primitives import hexstr
from borb.pdf.visitor.read.security.security_handler import SecurityHandler


class AES256SecurityHandler(SecurityHandler):
    """Authenticate and decrypt Standard Security Handler revision 6 PDFs."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, encryption: dict, password: typing.Union[str, bytes]) -> None:
        """Validate the supplied password and the encryption dictionary."""
        super().__init__(encryption=encryption)
        try:
            from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes  # type: ignore[import-not-found]
        except ModuleNotFoundError as error:
            if error.name != "cryptography":
                raise
            raise ImportError(
                "Reading encrypted PDFs requires 'cryptography'. Install it with \"pip install 'borb[encryption]'\"."
            ) from error

        self.__cipher = Cipher
        self.__aes = algorithms.AES
        self.__cbc = modes.CBC
        self.__ecb = modes.ECB

        supplied = self.__get_password_bytes(password)
        owner = AES256SecurityHandler.__get_pdf_bytes(
            key="O", value=encryption.get("O"), length=48
        )
        user = AES256SecurityHandler.__get_pdf_bytes(
            key="U", value=encryption.get("U"), length=48
        )
        owner_key = AES256SecurityHandler.__get_pdf_bytes(
            key="OE", value=encryption.get("OE"), length=32
        )
        user_key = AES256SecurityHandler.__get_pdf_bytes(
            key="UE", value=encryption.get("UE"), length=32
        )
        perms = AES256SecurityHandler.__get_pdf_bytes(
            key="Perms", value=encryption.get("Perms"), length=16
        )

        # ISO 32000-2, Algorithm 2.A: validate the credential and unwrap the file key.
        for entry, wrapped, associated_user in (
            (owner, owner_key, user),
            (user, user_key, b""),
        ):
            validation = self._get_password_hash(
                supplied, entry[32:40], associated_user
            )
            if hmac.compare_digest(validation, entry[:32]):
                key = self._get_password_hash(supplied, entry[40:48], associated_user)
                context = self.__cipher(
                    self.__aes(key), self.__cbc(bytes(16))
                ).decryptor()
                self.__key = context.update(wrapped) + context.finalize()
                break
        else:
            raise ValueError("The PDF password is missing or incorrect.")

        permissions = encryption.get("P")
        # The permissions field must be an integer, not a boolean.
        if type(permissions) is not int:
            raise ValueError("Invalid PDF permissions value.")

        # The PDF permissions value must fit in a signed 32-bit integer.
        if not -(2**31) <= permissions < 2**31:
            raise ValueError("Invalid PDF permissions value.")
        expected = permissions.to_bytes(4, "little", signed=True) + b"\xff" * 4
        expected += (b"T" if self._encrypt_metadata else b"F") + b"adb"
        context = self.__cipher(self.__aes(self.__key), self.__ecb()).decryptor()
        actual = context.update(perms) + context.finalize()
        if not hmac.compare_digest(actual[:12], expected):
            raise ValueError("Invalid encrypted PDF permissions block.")

    #
    # PRIVATE
    #

    @staticmethod
    def __decrypt_aes_payload(data: bytes, key: bytes) -> bytes:
        """Decrypt an AES payload with a prefixed IV and validate its padding."""
        from cryptography.hazmat.primitives.padding import PKCS7  # type: ignore[import-not-found]
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes  # type: ignore[import-not-found]

        # AES data needs an IV and at least one cipher block.
        if len(data) < 32:
            raise ValueError("Invalid encrypted PDF string or stream length.")

        # The payload must be a whole number of AES blocks.
        if len(data) % 16:
            raise ValueError("Invalid encrypted PDF string or stream length.")
        context = Cipher(algorithms.AES(key), modes.CBC(data[:16])).decryptor()
        plaintext = context.update(data[16:]) + context.finalize()
        unpadder = PKCS7(128).unpadder()
        try:
            return unpadder.update(plaintext) + unpadder.finalize()
        except ValueError:
            raise ValueError(
                "Invalid padding in encrypted PDF string or stream."
            ) from None

    @staticmethod
    def __get_password_bytes(password: typing.Union[str, bytes]) -> bytes:
        """Prepare the password bytes using SASLprep and the PDF length limit."""
        if isinstance(password, bytes):
            return password[:127]
        # RFC 4013: SASLprep uses Unicode 3.2 normalization and bidi rules.
        mapped = "".join(
            " " if stringprep.in_table_c12(character) else character
            for character in password
            if not stringprep.in_table_b1(character)
        )
        normalized = unicodedata.ucd_3_2_0.normalize("NFKC", mapped)
        prohibited = (
            stringprep.in_table_a1,
            stringprep.in_table_c12,
            stringprep.in_table_c21_c22,
            stringprep.in_table_c3,
            stringprep.in_table_c4,
            stringprep.in_table_c5,
            stringprep.in_table_c6,
            stringprep.in_table_c7,
            stringprep.in_table_c8,
            stringprep.in_table_c9,
        )
        if any(check(character) for character in normalized for check in prohibited):
            raise ValueError(
                "The PDF password contains a character prohibited by SASLprep."
            )
        # If any RandALCat character is present, SASLprep forbids LCat
        # characters and requires RandALCat at both ends of the password.
        if any(map(stringprep.in_table_d1, normalized)):
            if any(map(stringprep.in_table_d2, normalized)):
                raise ValueError(
                    "The PDF password violates the SASLprep bidirectional rules."
                )
            if not stringprep.in_table_d1(normalized[0]):
                raise ValueError(
                    "The PDF password violates the SASLprep bidirectional rules."
                )
            if not stringprep.in_table_d1(normalized[-1]):
                raise ValueError(
                    "The PDF password violates the SASLprep bidirectional rules."
                )
        return normalized.encode("utf-8")[:127]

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

    def _decrypt(
        self, cipher: str, data: bytes, generation_nr: int, object_nr: int
    ) -> bytes:
        """Decrypt an AESV3 payload using the authenticated file key."""
        # AESV3 uses the file key rather than a separate key for each object.
        return AES256SecurityHandler.__decrypt_aes_payload(data=data, key=self.__key)

    def _get_cipher_names(self) -> typing.Tuple[str, ...]:
        """Return the crypt filter algorithms supported by this security handler."""
        return ("AESV3",)

    def _get_password_hash(
        self, password: bytes, salt: bytes, associated_user: bytes
    ) -> bytes:
        """Compute the revision 6 password hash using Algorithm 2.B."""
        # ISO 32000-2, Algorithm 2.B.
        digest = hashlib.sha256(password + salt + associated_user).digest()
        iteration = 0
        encrypted = bytes(1)
        # Algorithm 2.B requires at least 64 rounds. The final ciphertext
        # byte determines whether additional rounds are needed.
        while iteration < 64 or encrypted[-1] > iteration - 32:
            block = (password + digest + associated_user) * 64
            context = self.__cipher(
                self.__aes(digest[:16]), self.__cbc(digest[16:32])
            ).encryptor()
            encrypted = context.update(block) + context.finalize()
            hash_func = (hashlib.sha256, hashlib.sha384, hashlib.sha512)[
                sum(encrypted[:16]) % 3
            ]
            digest = hash_func(encrypted).digest()
            iteration += 1
        return digest[:32]

    #
    # PUBLIC
    #

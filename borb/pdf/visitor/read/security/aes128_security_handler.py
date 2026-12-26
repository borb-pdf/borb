#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Decrypt PDF objects using the legacy AESV2 crypt filter."""


class AES128SecurityHandler:
    """Decrypt AESV2 payloads with the derived key for each indirect object."""

    #
    # CONSTRUCTOR
    #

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

    #
    # PUBLIC
    #

    @staticmethod
    def decrypt(data: bytes, key: bytes) -> bytes:
        """Decrypt an AESV2 payload using a 128-bit object key."""
        if len(key) != 16:
            raise ValueError("AESV2 requires a 128-bit object key.")
        return AES128SecurityHandler.__decrypt_aes_payload(data=data, key=key)

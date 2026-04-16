"""
EncryptionService — Fernet symmetric encryption/decryption.

Provides a thin, injectable service wrapper around the low-level helpers in
``app.utils.encryption`` so that the rest of the application works with a
single, testable interface.
"""

from __future__ import annotations

import structlog

from app.exceptions import EncryptionException
from app.utils.encryption import decrypt_bytes, encrypt_bytes

log = structlog.get_logger(__name__)


class EncryptionService:
    """
    Handles Fernet symmetric encryption for sensitive user data (e.g.
    LinkedIn OAuth tokens) that must be persisted in the database.

    Args:
        fernet_key: A URL-safe base-64-encoded 32-byte Fernet key, as
                    produced by ``cryptography.fernet.Fernet.generate_key()``.
                    Typically read from the ``FERNET_KEY`` environment variable.
    """

    def __init__(self, fernet_key: str) -> None:
        if not fernet_key:
            raise EncryptionException(
                "FERNET_KEY is not set. Cannot initialise EncryptionService."
            )
        self._key: bytes = fernet_key.encode("utf-8")

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def encrypt(self, plaintext: str) -> tuple[bytes, bytes]:
        """
        Encrypt *plaintext* and return ``(ciphertext, iv)``.

        A 16-byte random salt (IV) is prepended to the plaintext before
        encryption so that identical values produce different ciphertexts.
        Both values must be persisted together and supplied to
        :meth:`decrypt` later.

        Args:
            plaintext: The sensitive string to encrypt.

        Returns:
            A ``(ciphertext_bytes, iv_bytes)`` tuple.

        Raises:
            EncryptionException: On any Fernet-level failure.
        """
        log.debug("encrypting_data", plaintext_length=len(plaintext))
        ciphertext, iv = encrypt_bytes(plaintext, self._key)
        log.debug("encryption_success", ciphertext_length=len(ciphertext))
        return ciphertext, iv

    def decrypt(self, ciphertext: bytes, iv: bytes) -> str:
        """
        Decrypt *ciphertext* using the stored Fernet key.

        Args:
            ciphertext: The encrypted bytes returned by :meth:`encrypt`.
            iv: The 16-byte random salt returned by :meth:`encrypt`.

        Returns:
            The original plaintext string.

        Raises:
            EncryptionException: If the token is invalid, tampered, or the
                                  key does not match.
        """
        log.debug("decrypting_data", ciphertext_length=len(ciphertext))
        plaintext = decrypt_bytes(ciphertext, iv, self._key)
        log.debug("decryption_success", plaintext_length=len(plaintext))
        return plaintext

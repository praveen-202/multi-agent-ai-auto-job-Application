"""
Low-level encryption helpers used by EncryptionService.

Thin wrappers around the ``cryptography`` library's Fernet implementation so
that the rest of the application never has to import ``cryptography`` directly.
"""

from __future__ import annotations

import base64
import os

from cryptography.fernet import Fernet, InvalidToken

from app.exceptions import EncryptionException


def generate_fernet_key() -> str:
    """
    Generate a new URL-safe base-64-encoded 32-byte Fernet key.

    Returns:
        A string suitable for use as the ``FERNET_KEY`` environment variable.
    """
    return Fernet.generate_key().decode()


def encrypt_bytes(plaintext: str, key: bytes) -> tuple[bytes, bytes]:
    """
    Encrypt *plaintext* using Fernet symmetric encryption.

    Fernet includes authentication (HMAC-SHA256) so ciphertext integrity is
    guaranteed on decryption.  A random 16-byte salt is prepended to the
    plaintext before encryption so that identical plaintexts produce different
    ciphertexts.  The salt is also returned as the *iv* so that callers can
    store it alongside the ciphertext and pass it back to :func:`decrypt_bytes`.

    Args:
        plaintext: The string to encrypt.
        key: A 32-byte Fernet key (URL-safe base-64-encoded).

    Returns:
        A tuple of ``(ciphertext_bytes, iv_bytes)`` where *iv_bytes* is a
        16-byte random salt.

    Raises:
        EncryptionException: If encryption fails for any reason.
    """
    try:
        iv = os.urandom(16)
        salted = iv + plaintext.encode("utf-8")
        fernet = Fernet(key)
        ciphertext = fernet.encrypt(salted)
        return ciphertext, iv
    except Exception as exc:
        raise EncryptionException(f"Encryption failed: {exc}") from exc


def decrypt_bytes(ciphertext: bytes, iv: bytes, key: bytes) -> str:
    """
    Decrypt *ciphertext* that was produced by :func:`encrypt_bytes`.

    The *iv* (salt) is stripped from the decrypted payload before returning
    the original plaintext string.

    Args:
        ciphertext: The encrypted bytes from :func:`encrypt_bytes`.
        iv: The 16-byte salt returned by :func:`encrypt_bytes`.
        key: The same Fernet key used during encryption.

    Returns:
        The original plaintext string.

    Raises:
        EncryptionException: If the token is invalid, tampered, or the key is wrong.
    """
    try:
        fernet = Fernet(key)
        salted = fernet.decrypt(ciphertext)
        # Strip the 16-byte salt prefix
        plaintext = salted[len(iv):].decode("utf-8")
        return plaintext
    except InvalidToken as exc:
        raise EncryptionException("Decryption failed: invalid or tampered token.") from exc
    except Exception as exc:
        raise EncryptionException(f"Decryption failed: {exc}") from exc


def encode_key(raw_key: bytes) -> str:
    """Base-64 encode a raw key bytes object to a storable string."""
    return base64.urlsafe_b64encode(raw_key).decode()


def decode_key(encoded_key: str) -> bytes:
    """Decode a base-64 encoded key string back to bytes."""
    return base64.urlsafe_b64decode(encoded_key.encode())

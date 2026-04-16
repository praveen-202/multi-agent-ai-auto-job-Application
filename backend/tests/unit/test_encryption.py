"""
Unit tests for the EncryptionService.

Verifies encrypt/decrypt round-trips, ciphertext uniqueness (IV randomness),
and error handling for invalid data.
"""

from __future__ import annotations

import pytest
from cryptography.fernet import Fernet

from app.exceptions import EncryptionException
from app.services.encryption_service import EncryptionService

# A valid test key (DO NOT use in production)
_TEST_KEY = Fernet.generate_key().decode()
_WRONG_KEY = Fernet.generate_key().decode()


@pytest.fixture()
def enc_service():
    return EncryptionService(_TEST_KEY)


@pytest.fixture()
def wrong_key_service():
    return EncryptionService(_WRONG_KEY)


class TestEncryptDecryptRoundtrip:
    def test_basic_string(self, enc_service):
        """Encrypting and then decrypting should reproduce the original string."""
        plaintext = "Hello, World!"
        ciphertext, iv = enc_service.encrypt(plaintext)
        recovered = enc_service.decrypt(ciphertext, iv)
        assert recovered == plaintext

    def test_empty_string(self, enc_service):
        """Empty string should round-trip cleanly."""
        plaintext = ""
        ciphertext, iv = enc_service.encrypt(plaintext)
        recovered = enc_service.decrypt(ciphertext, iv)
        assert recovered == plaintext

    def test_unicode_string(self, enc_service):
        """Unicode characters (non-ASCII) should round-trip correctly."""
        plaintext = "こんにちは世界 🚀 naïve café"
        ciphertext, iv = enc_service.encrypt(plaintext)
        recovered = enc_service.decrypt(ciphertext, iv)
        assert recovered == plaintext

    def test_json_payload(self, enc_service):
        """JSON string representing OAuth state should round-trip."""
        import json

        state = {
            "access_token": "ya29.token_value",
            "refresh_token": "1//refresh_token",
            "expires_in": 3600,
        }
        plaintext = json.dumps(state)
        ciphertext, iv = enc_service.encrypt(plaintext)
        recovered_str = enc_service.decrypt(ciphertext, iv)
        recovered = json.loads(recovered_str)
        assert recovered["access_token"] == state["access_token"]
        assert recovered["refresh_token"] == state["refresh_token"]


class TestIVRandomness:
    def test_different_ciphertexts_same_plaintext(self, enc_service):
        """
        Two encryptions of the same plaintext should produce different ciphertexts
        because each call uses a fresh random IV / salt.
        """
        plaintext = "identical input"
        ct1, iv1 = enc_service.encrypt(plaintext)
        ct2, iv2 = enc_service.encrypt(plaintext)

        # Ciphertexts must differ
        assert ct1 != ct2
        # IVs must differ (random salts)
        assert iv1 != iv2

    def test_decrypt_with_original_iv(self, enc_service):
        """
        Decryption must use the matching IV; mixing IVs from different encryptions
        should still work because Fernet stores the IV internally, but our
        service uses the stored IV to strip the salt prefix.
        """
        plaintext = "sensitive data"
        ct, iv = enc_service.encrypt(plaintext)
        assert enc_service.decrypt(ct, iv) == plaintext


class TestDecryptErrors:
    def test_decrypt_invalid_data(self, enc_service):
        """Passing random bytes as ciphertext should raise EncryptionException."""
        with pytest.raises(EncryptionException):
            enc_service.decrypt(b"this is not a valid fernet token", b"\x00" * 16)

    def test_decrypt_wrong_key(self, enc_service, wrong_key_service):
        """Decrypting with a different key should raise EncryptionException."""
        plaintext = "secret"
        ciphertext, iv = enc_service.encrypt(plaintext)

        with pytest.raises(EncryptionException):
            wrong_key_service.decrypt(ciphertext, iv)

    def test_decrypt_truncated_ciphertext(self, enc_service):
        """Truncated ciphertext should raise EncryptionException."""
        plaintext = "some data"
        ciphertext, iv = enc_service.encrypt(plaintext)

        with pytest.raises(EncryptionException):
            enc_service.decrypt(ciphertext[:10], iv)


class TestInitialisationErrors:
    def test_empty_key_raises(self):
        """Empty key string should raise EncryptionException on instantiation."""
        with pytest.raises(EncryptionException):
            EncryptionService("")

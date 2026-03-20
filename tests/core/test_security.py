import pytest
from app.core.security import (
    generate_api_key,
    encrypt_api_key,
    decrypt_api_key,
    verify_password,
    get_password_hash,
    create_access_token,
    decode_access_token,
)


class TestAPIKeyGeneration:
    def test_generate_api_key_default_prefix(self):
        key = generate_api_key()
        assert key.startswith("sk-ai-gw-")
        assert len(key) > 20

    def test_generate_api_key_custom_prefix(self):
        key = generate_api_key(prefix="sk-test")
        assert key.startswith("sk-test-")

    def test_generate_api_key_uniqueness(self):
        keys = [generate_api_key() for _ in range(100)]
        assert len(set(keys)) == 100


class TestEncryption:
    def test_encrypt_decrypt_roundtrip(self):
        original = "sk-test-api-key-12345"
        encrypted = encrypt_api_key(original)
        decrypted = decrypt_api_key(encrypted)
        assert decrypted == original
        assert encrypted != original

    def test_encrypted_key_is_different(self):
        key1 = "key-one"
        key2 = "key-two"
        enc1 = encrypt_api_key(key1)
        enc2 = encrypt_api_key(key2)
        assert enc1 != enc2


class TestPasswordHashing:
    def test_password_hash_and_verify(self):
        password = "securepassword123"
        hashed = get_password_hash(password)
        assert verify_password(password, hashed)
        assert not verify_password("wrongpassword", hashed)

    def test_different_passwords_different_hashes(self):
        hash1 = get_password_hash("password1")
        hash2 = get_password_hash("password1")
        assert hash1 != hash2


class TestJWTToken:
    def test_create_and_decode_token(self):
        data = {"sub": "user123", "role": "admin"}
        token = create_access_token(data)
        decoded = decode_access_token(token)
        assert decoded["sub"] == "user123"
        assert decoded["role"] == "admin"

    def test_decode_invalid_token_returns_none(self):
        result = decode_access_token("invalid.token.here")
        assert result is None

    def test_token_contains_expiration(self):
        data = {"sub": "user123"}
        token = create_access_token(data)
        decoded = decode_access_token(token)
        assert "exp" in decoded

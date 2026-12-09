"""Field-level encryption at rest with AES-256-GCM (authenticated encryption).

Stored format: "v1:" + base64(nonce[12] || ciphertext || tag[16])
The associated data (AAD) binds a ciphertext to its column, so a value copied
into a different column fails authentication instead of decrypting.
"""
import base64
import binascii
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PREFIX = "v1:"
NONCE_BYTES = 12


class FieldCipher:
    def __init__(self, b64_key: str):
        try:
            key = base64.b64decode(b64_key, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise RuntimeError("ENCRYPTION_KEY must be base64 (generate: openssl rand -base64 32)") from exc
        if len(key) != 32:
            raise RuntimeError("ENCRYPTION_KEY must decode to exactly 32 bytes (AES-256)")
        self._aead = AESGCM(key)

    def encrypt(self, plaintext: str, aad: str) -> str:
        nonce = os.urandom(NONCE_BYTES)  # never reuse a nonce with the same key
        ct = self._aead.encrypt(nonce, plaintext.encode("utf-8"), aad.encode("utf-8"))
        return PREFIX + base64.b64encode(nonce + ct).decode("ascii")

    def decrypt(self, token: str, aad: str) -> str:
        if not token.startswith(PREFIX):
            raise ValueError("Unknown ciphertext format")
        raw = base64.b64decode(token[len(PREFIX):])
        nonce, ct = raw[:NONCE_BYTES], raw[NONCE_BYTES:]
        # Raises cryptography.exceptions.InvalidTag if the data or key is wrong.
        return self._aead.decrypt(nonce, ct, aad.encode("utf-8")).decode("utf-8")

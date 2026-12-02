"""
ThermoGuard AI - Cryptographic Utilities (AES-256-GCM)
Provides authenticated encryption for sensitive data at rest (SQLite alerts &
system events) and telemetry payloads in transit.
"""

import base64
import hashlib
import json
import os
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_ENC_PREFIX = "enc:v1:"
_NONCE_SIZE = 12  # 96-bit standard nonce for AES-GCM
_DEFAULT_DEV_SECRET = "thermoguard-local-dev-key-change-in-production"


def _get_aes_key() -> bytes:
    """Derives a 256-bit (32-byte) AES key from THERMOGUARD_ENCRYPTION_KEY."""
    raw = os.getenv("THERMOGUARD_ENCRYPTION_KEY") or os.getenv("SECRET_KEY") or _DEFAULT_DEV_SECRET
    return hashlib.sha256(raw.encode("utf-8")).digest()


def is_encrypted(value: str | None) -> bool:
    """Returns True if the string carries the ThermoGuard encrypted envelope prefix."""
    return isinstance(value, str) and value.startswith(_ENC_PREFIX)


def encrypt_text(plaintext: str) -> str:
    """
    Encrypts a UTF-8 string using AES-256-GCM with a random 96-bit nonce.
    Returns an envelope string: 'enc:v1:<base64url(nonce || ciphertext || tag)>'.
    """
    if not isinstance(plaintext, str):
        plaintext = str(plaintext)

    key = _get_aes_key()
    nonce = os.urandom(_NONCE_SIZE)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext.encode("utf-8"), None)
    token = base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")
    return f"{_ENC_PREFIX}{token}"


def decrypt_text(value: str) -> str:
    """
    Decrypts an 'enc:v1:...' AES-256-GCM envelope back to UTF-8 plaintext.
    Legacy unencrypted strings without the prefix are returned as-is.
    """
    if not isinstance(value, str) or not value.startswith(_ENC_PREFIX):
        return value

    token = value[len(_ENC_PREFIX) :]
    raw = base64.urlsafe_b64decode(token.encode("ascii"))
    if len(raw) <= _NONCE_SIZE:
        raise ValueError("Encrypted payload is too short")

    nonce = raw[:_NONCE_SIZE]
    ciphertext = raw[_NONCE_SIZE:]
    key = _get_aes_key()
    try:
        plaintext_bytes = AESGCM(key).decrypt(nonce, ciphertext, None)
    except InvalidTag as exc:
        raise ValueError("Decryption failed: invalid key or tampered data") from exc
    return plaintext_bytes.decode("utf-8")


def encrypt_json(payload: dict[str, Any]) -> str:
    """Serializes a dict to JSON and encrypts it with AES-256-GCM."""
    return encrypt_text(json.dumps(payload, separators=(",", ":")))


def decrypt_json(token: str) -> dict[str, Any]:
    """Decrypts an AES-256-GCM token and parses the resulting JSON object."""
    plaintext = decrypt_text(token)
    data = json.loads(plaintext)
    if not isinstance(data, dict):
        raise ValueError("Decrypted payload must be a JSON object")
    return data

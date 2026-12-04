"""Synthetic source fixtures. The scanner never imports or runs this module."""

from cryptography.hazmat.primitives.asymmetric import rsa, ec, x25519, ed25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import hashlib


def classical_inventory_example(key_bytes):
    signing_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    curve = ec.SECP256K1()
    exchange_key = x25519.X25519PrivateKey.generate()
    identity_key = ed25519.Ed25519PrivateKey.generate()
    payload_cipher = AESGCM(key_bytes)
    fingerprint = hashlib.sha256(b"synthetic example")
    return signing_key, curve, exchange_key, identity_key, payload_cipher, fingerprint


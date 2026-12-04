"""Explicit policy. Categories describe migration work, never exploitability."""

from dataclasses import dataclass

FIPS203 = "https://csrc.nist.gov/pubs/fips/203/final"
FIPS204 = "https://csrc.nist.gov/pubs/fips/204/final"
FIPS205 = "https://csrc.nist.gov/pubs/fips/205/final"
DISCOVERY = "https://www.nccoe.nist.gov/applied-cryptography/migration-to-pqc"
BIP340 = "https://github.com/bitcoin/bips/blob/master/bip-0340.mediawiki"


@dataclass(frozen=True)
class Rule:
    id: str
    algorithm: str
    purpose: str
    category: str
    explanation: str
    recommendation: str
    references: tuple[str, ...]


RULES = {
    "rsa": Rule("PQR001", "RSA", "purpose_unknown", "migration_candidate",
                "RSA relies on integer factorization, which is vulnerable to a sufficiently capable quantum computer.",
                "Identify whether this key is used for signatures or key establishment. Evaluate ML-DSA/SLH-DSA for signatures or ML-KEM for key establishment through supported protocols and libraries; these are not drop-in replacements.",
                (FIPS203, FIPS204, FIPS205)),
    "ec": Rule("PQR002", "Elliptic-curve key", "purpose_unknown", "migration_candidate",
               "Elliptic-curve public-key cryptography relies on discrete logarithms. The call alone does not identify signing versus key agreement.",
               "Trace the key's consumers. For ECDH evaluate protocol-level PQ key establishment; for ECDSA evaluate a supported PQ signature scheme. Record provider and interoperability constraints.",
               (FIPS203, FIPS204)),
    "ecdsa": Rule("PQR003", "ECDSA", "signature", "migration_candidate",
                  "ECDSA signatures are vulnerable to quantum key recovery given a sufficiently capable quantum computer and the public key.",
                  "Inventory verifiers, stored signatures and certificate chains. Evaluate ML-DSA or SLH-DSA with compatible libraries and protocols; do not just rename an algorithm.",
                  (FIPS204, FIPS205)),
    "ed25519": Rule("PQR004", "Ed25519 / Ed448", "signature", "migration_candidate",
                    "EdDSA is elliptic-curve cryptography; the modern curve does not make it post-quantum.",
                    "Plan signer/verifier compatibility, key storage and signature-size tests for ML-DSA or SLH-DSA in supported implementations.",
                    (FIPS204, FIPS205)),
    "dh": Rule("PQR005", "DH / ECDH / X25519 / X448", "key_agreement", "migration_candidate",
               "Classical discrete-log key agreement can expose captured sessions to future quantum decryption; forward secrecy alone does not solve this threat.",
               "Prioritize long-lived confidential data. Evaluate standardized, supported ML-KEM or hybrid protocol deployments and test negotiation and fallback behavior.",
               (FIPS203,)),
    "secp256k1": Rule("PQR006", "secp256k1", "curve_configuration", "migration_candidate",
                      "secp256k1 is a classical elliptic curve, also used by Bitcoin. A source-code match does not establish wallet or UTXO exposure.",
                      "Identify the actual protocol and signing flow. Bitcoin changes require protocol consensus and wallet support; this scanner does not migrate coins or assess a wallet.",
                      (BIP340, DISCOVERY)),
    "aes": Rule("PQR007", "AES", "symmetric_encryption", "context_review",
                "Symmetric encryption has a different quantum threat model from RSA/ECC. Detecting AES is not evidence it is broken.",
                "Review key size, mode, nonce handling and key establishment separately. ML-KEM establishes secrets; it does not replace bulk AES encryption.",
                (FIPS203, DISCOVERY)),
    "sha256": Rule("PQR008", "SHA-256 / SHA-384 / SHA-512", "hash", "context_review",
                   "Hash functions have different preimage and collision security considerations; Shor's RSA/ECC key-recovery attack does not directly apply.",
                   "Document whether the hash is used for integrity, signatures, commitments or another purpose. Do not label SHA-256 as broken based on a code match.",
                   (DISCOVERY,)),
    "mlkem": Rule("PQR009", "ML-KEM", "key_establishment", "pqc_candidate",
                  "An ML-KEM API name is a candidate use of the FIPS 203 mechanism, not evidence of a validated implementation or secure integration.",
                  "Verify the provider version, parameter set, protocol, error handling and interoperability. Check official errata and the implementation's security review.",
                  (FIPS203,)),
    "mldsa": Rule("PQR010", "ML-DSA", "signature", "pqc_candidate",
                  "An ML-DSA API name is a candidate use of the FIPS 204 signature scheme; it is not a certification.",
                  "Verify implementation provenance, parameter set, randomness, key storage, verifier compatibility and official errata.",
                  (FIPS204,)),
    "slhdsa": Rule("PQR011", "SLH-DSA", "signature", "pqc_candidate",
                   "An SLH-DSA API name is a candidate use of the FIPS 205 stateless hash-based signature scheme, not proof that the whole system is quantum-resistant.",
                   "Verify the exact implementation and parameters; measure signature sizes and sign/verify latency against application requirements.",
                   (FIPS205,)),
}


PYTHON_APIS = {
    "cryptography.hazmat.primitives.asymmetric.rsa.generate_private_key": "rsa",
    "cryptography.hazmat.primitives.asymmetric.ec.generate_private_key": "ec",
    "cryptography.hazmat.primitives.asymmetric.ec.ECDSA": "ecdsa",
    "cryptography.hazmat.primitives.asymmetric.ec.ECDH": "dh",
    "cryptography.hazmat.primitives.asymmetric.ec.SECP256K1": "secp256k1",
    "cryptography.hazmat.primitives.asymmetric.dh.generate_parameters": "dh",
    "cryptography.hazmat.primitives.asymmetric.x25519.X25519PrivateKey.generate": "dh",
    "cryptography.hazmat.primitives.asymmetric.x448.X448PrivateKey.generate": "dh",
    "cryptography.hazmat.primitives.asymmetric.ed25519.Ed25519PrivateKey.generate": "ed25519",
    "cryptography.hazmat.primitives.asymmetric.ed448.Ed448PrivateKey.generate": "ed25519",
    "cryptography.hazmat.primitives.ciphers.algorithms.AES": "aes",
    "cryptography.hazmat.primitives.ciphers.aead.AESGCM": "aes",
    "cryptography.hazmat.primitives.hashes.SHA256": "sha256",
    "cryptography.hazmat.primitives.hashes.SHA384": "sha256",
    "cryptography.hazmat.primitives.hashes.SHA512": "sha256",
    "hashlib.sha256": "sha256", "hashlib.sha384": "sha256", "hashlib.sha512": "sha256",
    "Crypto.PublicKey.RSA.generate": "rsa", "Cryptodome.PublicKey.RSA.generate": "rsa",
    "Crypto.Cipher.AES.new": "aes", "Cryptodome.Cipher.AES.new": "aes",
}

for parameter in ("512", "768", "1024"):
    PYTHON_APIS[f"pqcrypto.kem.ml_kem_{parameter}.generate_keypair"] = "mlkem"
for parameter in ("44", "65", "87"):
    PYTHON_APIS[f"pqcrypto.sign.ml_dsa_{parameter}.generate_keypair"] = "mldsa"


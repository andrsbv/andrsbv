"""Positive interoperability trials using ephemeral keys and two library APIs."""

import csv
import platform
import sys
from hmac import compare_digest
from importlib.metadata import version

from cryptography.hazmat.backends.openssl.backend import backend
from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem
from pqcrypto.kem import ml_kem_768, ml_kem_1024
from pqcrypto.sign import ml_dsa_44, ml_dsa_65, ml_dsa_87

MESSAGES = (b"", b"\x00", bytes(range(256)) * 4, bytes(range(256)) * 64)
CONTEXTS = (None, b"release-manifest")
SIGNATURES = (
    ("ML-DSA-44", ml_dsa_44, mldsa.MLDSA44PrivateKey, mldsa.MLDSA44PublicKey),
    ("ML-DSA-65", ml_dsa_65, mldsa.MLDSA65PrivateKey, mldsa.MLDSA65PublicKey),
    ("ML-DSA-87", ml_dsa_87, mldsa.MLDSA87PrivateKey, mldsa.MLDSA87PublicKey),
)
KEMS = (
    ("ML-KEM-768", ml_kem_768, mlkem.MLKEM768PrivateKey, mlkem.MLKEM768PublicKey),
    ("ML-KEM-1024", ml_kem_1024, mlkem.MLKEM1024PrivateKey, mlkem.MLKEM1024PublicKey),
)


def sign_trials(dsa, private_key, public_key, message, context, trials):
    sizes = set()
    for _ in range(trials):
        signer = private_key.generate()
        pk = signer.public_key().public_bytes_raw()
        signature = signer.sign(message, context)
        if dsa.verify(pk, message, signature, context) is not None:
            raise ValueError("Unexpected pqcrypto verification result")
        sizes.add((len(pk), len(signature)))

        pk, sk = dsa.keygen()
        signature = dsa.sign(sk, message, context)
        public_key.from_public_bytes(pk).verify(signature, message, context)
        sizes.add((len(pk), len(signature)))
    return sizes


def kem_trials(kem, private_key, public_key, trials):
    sizes = set()
    for _ in range(trials):
        recipient = private_key.generate()
        pk = recipient.public_key().public_bytes_raw()
        ciphertext, shared = kem.encaps(pk)
        if not compare_digest(shared, recipient.decapsulate(ciphertext)):
            raise ValueError("OpenSSL decapsulation mismatch")
        sizes.add((len(pk), len(ciphertext)))

        pk, sk = kem.keygen()
        shared, ciphertext = public_key.from_public_bytes(pk).encapsulate()
        if not compare_digest(shared, kem.decaps(sk, ciphertext)):
            raise ValueError("pqcrypto decapsulation mismatch")
        sizes.add((len(pk), len(ciphertext)))
    return sizes


def measure():
    for name, dsa, private_key, public_key in SIGNATURES:
        for message in MESSAGES:
            for context in CONTEXTS:
                trials = 25
                sizes = sign_trials(
                    dsa, private_key, public_key, message, context, trials
                )
                if len(sizes) != 1:
                    raise ValueError(f"Inconsistent sizes for {name}")
                yield (
                    name,
                    len(message),
                    len(context or b""),
                    trials,
                    trials,
                    *sizes.pop(),
                )
    for name, kem, private_key, public_key in KEMS:
        trials = 100
        sizes = kem_trials(kem, private_key, public_key, trials)
        if len(sizes) != 1:
            raise ValueError(f"Inconsistent sizes for {name}")
        yield name, "", "", trials, trials, *sizes.pop()


if __name__ == "__main__":
    print(
        "Python",
        platform.python_version(),
        "pqcrypto",
        version("pqcrypto"),
        "cryptography",
        version("cryptography"),
        backend.openssl_version_text(),
        file=sys.stderr,
    )
    # Emit only a complete run. No key, signature, ciphertext or secret is serialized.
    rows = list(measure())
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        (
            "algorithm",
            "message_bytes",
            "context_bytes",
            "openssl_to_pqcrypto",
            "pqcrypto_to_openssl",
            "public_key_bytes",
            "signature_or_ciphertext_bytes",
        )
    )
    writer.writerows(rows)

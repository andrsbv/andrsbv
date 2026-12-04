"""API-name fixture only; no dependency, execution or certification implied."""

from pqcrypto.kem.ml_kem_768 import generate_keypair
from pqcrypto.sign.ml_dsa_65 import generate_keypair as signature_pair


def candidate_usage():
    return generate_keypair(), signature_pair()


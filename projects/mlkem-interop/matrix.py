"""Route valid ML-KEM messages between local workers. Write only the final counts."""

import argparse
import csv
import hmac
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from itertools import product
from pathlib import Path

WORKERS = {
    "Go": ("go-peer", "go"),
    "CIRCL": ("go-peer", "circl"),
    "BoringSSL": ("boringssl",),
    "AWS-LC": ("awslc",),
    "OpenSSL": ("openssl",),
}
SIZES = {768: (1184, 1088), 1024: (1568, 1568)}
DIGEST_BYTES = 32


@contextmanager
def worker(directory, name, level):
    binary, *args = WORKERS[name]
    cmd = [directory / binary, *args, str(level)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:

        def request(op, response_size, payload=b""):
            proc.stdin.write(op + payload)
            proc.stdin.flush()
            data = proc.stdout.read(response_size)
            if len(data) != response_size:
                raise RuntimeError(f"{name} ML-KEM-{level} incomplete {op!r} reply")
            return data

        try:
            yield request
            proc.stdin.close()
            if proc.wait(timeout=10) != 0 or proc.stdout.read(1):
                raise RuntimeError(f"{name} ML-KEM-{level} worker failed")
        finally:
            if proc.poll() is None:
                proc.kill()


def measure(directory, level, rounds):
    pk_size, ct_size = SIZES[level]
    matches = dict.fromkeys(product(WORKERS, repeat=2), 0)
    public_keys, confirmations = set(), set()
    with ExitStack() as stack:
        peers = {
            name: stack.enter_context(worker(directory, name, level))
            for name in WORKERS
        }
        for _ in range(rounds):
            for owner, receive in peers.items():
                pk = receive(b"G", pk_size)
                if pk in public_keys:
                    raise RuntimeError(f"repeated public key from {owner}")
                public_keys.add(pk)
                # Keep the row key fixed while each column encapsulates independently.
                for sender, send in peers.items():
                    reply = send(b"E", ct_size + DIGEST_BYTES, pk)
                    ct, expected = reply[:ct_size], reply[ct_size:]
                    actual = receive(b"D", DIGEST_BYTES, ct)
                    if not hmac.compare_digest(actual, expected):
                        raise RuntimeError(
                            f"ML-KEM-{level} mismatch at {owner}/{sender}"
                        )
                    if expected in confirmations:
                        raise RuntimeError(f"repeated confirmation at {owner}/{sender}")
                    confirmations.add(expected)
                    matches[owner, sender] += 1
    return [
        (level, owner, sender, pk_size, ct_size, rounds, count)
        for (owner, sender), count in matches.items()
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory", type=Path, help="directory containing the test workers"
    )
    parser.add_argument("--rounds", type=int, default=32)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("rounds must be positive")
    rows = [
        row
        for level in SIZES
        for row in measure(args.directory.resolve(), level, args.rounds)
    ]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        (
            "level",
            "owner",
            "sender",
            "public_bytes",
            "ciphertext_bytes",
            "trials",
            "matches",
        )
    )
    writer.writerows(rows)


if __name__ == "__main__":
    main()

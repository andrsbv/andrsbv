"""Check the counting and routing logic using opaque labels in place of keys."""

import io
import sys
import unittest
from contextlib import contextmanager, redirect_stdout
from unittest.mock import patch

import matrix


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.skip_match = False
        self.repeat = False

    @contextmanager
    def labels(self, directory, name, level):
        key = None
        pk_size, ct_size = matrix.SIZES[level]

        def request(op, size, payload=b""):
            nonlocal key
            self.events.append((name, op))
            label = str(len(self.events)).encode("ascii")
            if op == b"G":
                key = label.ljust(pk_size)
                return key
            if op == b"E":
                self.assertEqual(len(payload), pk_size)
                # Carry the row and column tags in the simulated ciphertext.
                tag = bytes(32) if self.repeat else label.ljust(32)
                return (payload[:16] + tag).ljust(ct_size) + tag
            self.assertEqual(op, b"D")
            self.assertEqual(payload[:16], key[:16])
            self.assertEqual(len(payload), ct_size)
            return bytes(32) if self.skip_match else payload[16:48]

        yield request

    def run_matrix(self):
        with patch.object(matrix, "worker", self.labels):
            return matrix.measure(None, 768, rounds=2)

    def test_one_key_per_row_per_round(self):
        rows = self.run_matrix()
        self.assertEqual(len(rows), 25)
        self.assertTrue(all(r[-2:] == (2, 2) for r in rows))
        expected = []
        for _ in range(2):
            for owner in matrix.WORKERS:
                expected.append((owner, b"G"))
                for sender in matrix.WORKERS:
                    expected.extend(((sender, b"E"), (owner, b"D")))
        self.assertEqual(self.events, expected)

    def test_repeated_confirmation_stops_run(self):
        self.repeat = True
        with self.assertRaisesRegex(RuntimeError, "repeated confirmation"):
            self.run_matrix()

    def test_no_partial_csv_on_mismatch(self):
        self.skip_match = True
        output = io.StringIO()
        with (
            patch.object(matrix, "worker", self.labels),
            patch.object(sys, "argv", ["matrix.py", "."]),
            redirect_stdout(output),
            self.assertRaisesRegex(RuntimeError, "mismatch"),
        ):
            matrix.main()
        self.assertEqual(output.getvalue(), "")


if __name__ == "__main__":
    unittest.main()

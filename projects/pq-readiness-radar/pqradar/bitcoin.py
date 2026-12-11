"""Offline evidence from supplied Bitcoin output scripts, never a wallet verdict.

Only exact serialized SEC keys in P2PK/bare-multisig outputs feed the
cross-output HASH160 index. Locally supplied redeem/witness scripts do not.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat

from . import __version__

MAX_EXPORT_BYTES = 2_000_000
MAX_OUTPUTS = 2000
MAX_SCRIPT_BYTES = 10000
MAX_LINKS = 8
FIELD_PRIME = 2**256 - 2**32 - 977
HEX = re.compile(r"[0-9a-fA-F]*\Z")
STATES = ("key_visible", "key_linked", "commitment_only", "script_policy_unknown", "unspendable_template", "unsupported", "invalid")
REFERENCES = {
    "core": "https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/listunspent/",
    "segwit": "https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki",
    "taproot": "https://github.com/bitcoin/bips/blob/master/bip-0341.mediawiki",
    "p2sh": "https://github.com/bitcoin/bips/blob/master/bip-0016.mediawiki",
    "schnorr": "https://github.com/bitcoin/bips/blob/master/bip-0340.mediawiki",
}


def hash160(value):
    try:
        return hashlib.new("ripemd160", hashlib.sha256(value).digest()).digest()
    except ValueError as exc:
        raise ValueError("This Python/OpenSSL build does not provide RIPEMD-160") from exc


def script_bytes(value):
    if not isinstance(value, str) or not value or len(value) > MAX_SCRIPT_BYTES * 2 or len(value) % 2 or not HEX.fullmatch(value):
        raise ValueError("invalid_script_hex")
    return bytes.fromhex(value)


def valid_x(x):
    if x >= FIELD_PRIME:
        return False
    rhs = (pow(x, 3, FIELD_PRIME) + 7) % FIELD_PRIME
    y = pow(rhs, (FIELD_PRIME + 1) // 4, FIELD_PRIME)
    return pow(y, 2, FIELD_PRIME) == rhs


def valid_sec(key):
    if len(key) == 33 and key[0] in (2, 3):
        return valid_x(int.from_bytes(key[1:], "big"))
    if len(key) == 65 and key[0] == 4:
        x, y = int.from_bytes(key[1:33], "big"), int.from_bytes(key[33:], "big")
        return x < FIELD_PRIME and y < FIELD_PRIME and pow(y, 2, FIELD_PRIME) == (pow(x, 3, FIELD_PRIME) + 7) % FIELD_PRIME
    return False


@dataclass(frozen=True)
class Script:
    kind: str
    assessment: str
    keys: tuple = ()
    key_hash: bytes = b""
    commitment: bytes = b""


def classify(script):
    if len(script) == 25 and script[:3] == b"\x76\xa9\x14" and script[-2:] == b"\x88\xac":
        return Script("p2pkh", "commitment_only", key_hash=script[3:23])
    if len(script) == 22 and script[:2] == b"\x00\x14":
        return Script("p2wpkh", "commitment_only", key_hash=script[2:])
    if len(script) == 23 and script[:2] == b"\xa9\x14" and script[-1:] == b"\x87":
        return Script("p2sh", "script_policy_unknown", commitment=script[2:22])
    if len(script) == 34 and script[:2] == b"\x00\x20":
        return Script("p2wsh", "script_policy_unknown", commitment=script[2:])
    if len(script) == 34 and script[:2] == b"\x51\x20":
        if not valid_x(int.from_bytes(script[2:], "big")):
            raise ValueError("taproot_key_not_curve_point")
        return Script("p2tr", "key_visible")
    if len(script) in (35, 67) and script[0] == len(script) - 2 and script[-1] == 0xac:
        key = script[1:-1]
        if not valid_sec(key):
            raise ValueError("invalid_sec_public_key")
        return Script("p2pk", "key_visible", keys=(key,))
    if len(script) >= 3 and 0x51 <= script[0] <= 0x60 and script[-1] == 0xae:
        pos, keys = 1, []
        while pos < len(script) - 2 and script[pos] in (33, 65):
            width = script[pos]
            key = script[pos + 1:pos + 1 + width]
            if not valid_sec(key):
                raise ValueError("invalid_sec_public_key")
            keys.append(key)
            pos += width + 1
        if pos == len(script) - 2 and 1 <= len(keys) <= 16 and script[-2] == 0x50 + len(keys) and script[0] - 0x50 <= len(keys):
            return Script("bare_multisig", "key_visible", tuple(keys))
    if script[:1] == b"\x6a":
        return Script("op_return", "unspendable_template")
    return Script("unknown", "unsupported")


def local_commitments(row, outer):
    """Verify supplied preimages without treating local knowledge as public."""
    checks = []
    current = outer
    if outer.kind == "p2sh" and "redeemScript" in row:
        raw = script_bytes(row["redeemScript"])
        if hash160(raw) != outer.commitment:
            raise ValueError("redeem_script_commitment_mismatch")
        current = classify(raw)
        checks.append({"field": "redeemScript", "verified": True, "template": current.kind})
    elif "redeemScript" in row:
        raise ValueError("redeem_script_without_p2sh")
    if current.kind == "p2wsh" and "witnessScript" in row:
        raw = script_bytes(row["witnessScript"])
        if hashlib.sha256(raw).digest() != current.commitment:
            raise ValueError("witness_script_commitment_mismatch")
        inner = classify(raw)
        checks.append({"field": "witnessScript", "verified": True, "template": inner.kind})
    elif "witnessScript" in row:
        raise ValueError("witness_script_without_verified_p2wsh")
    return checks


EXPLANATIONS = {
    "key_visible": "Public-key material is visible in this supplied output script. This is an observation about the export, not proof of a practical attack.",
    "key_linked": "The key hash matches HASH160 of exact SEC public-key bytes visible in another supplied output. Matching source records are listed; no transaction history was queried.",
    "commitment_only": "This output contains a key hash. No matching serialized key was found in the supported visible-key index. A prior spend, another export or public information may still reveal it.",
    "script_policy_unknown": "This output commits to a script. Verified local preimages, when supplied, are reported separately and do not prove that the script was revealed on-chain.",
    "unspendable_template": "The supplied script begins with OP_RETURN. This output is outside the signing-key exposure inventory.",
    "unsupported": "The output does not match a supported canonical template. Its spending policy and key exposure are unresolved.",
    "invalid": "The input record or a supplied commitment could not be validated. It is excluded from the visible-key index.",
}
FOLLOW_UP = {
    "key_visible": "Document the signing scheme and ownership with the wallet maintainer; track protocol migration proposals without inferring activation.",
    "key_linked": "Review the linked output records and key reuse. The link does not prove ownership, spendability or successful signature forgery.",
    "commitment_only": "Review address/key reuse and historical spends locally. A hash commitment is not a post-quantum signature scheme.",
    "script_policy_unknown": "Obtain the relevant non-secret script policy locally and review prior disclosures. Verify commitments before interpreting a supplied script.",
    "unspendable_template": "Check why this record appears in the export; no funds or signing keys are inferred.",
    "unsupported": "Add a minimal synthetic fixture and request template support. Do not treat unsupported as safe.",
    "invalid": "Regenerate the local export or correct the indicated field, then repeat the analysis.",
}


def _outpoint(row):
    if "txid" not in row and "vout" not in row:
        return None
    txid, vout = row.get("txid"), row.get("vout")
    if not isinstance(txid, str) or len(txid) != 64 or not HEX.fullmatch(txid) or type(vout) is not int or not 0 <= vout <= 0xffffffff:
        raise ValueError("invalid_outpoint_metadata")
    return txid.lower(), vout


def analyze_outputs(rows):
    if not isinstance(rows, list) or len(rows) > MAX_OUTPUTS:
        raise ValueError("Expected a JSON array with at most 2000 output records")
    # Fail explicitly on builds without RIPEMD-160 rather than quietly omitting links.
    hash160(b"")
    records, parsed = [], []
    outpoints = Counter()
    for row in rows:
        if isinstance(row, dict):
            try:
                point = _outpoint(row)
                if point:
                    outpoints[point] += 1
            except ValueError:
                pass
    for index, row in enumerate(rows):
        record = {"record_id": f"output-{index + 1:04d}", "input_index": index,
                  "script_type": "unknown", "assessment": "invalid", "reused_reported": None,
                  "local_commitments": [], "linked_records": [], "matching_output_count": 0}
        info = None
        try:
            if not isinstance(row, dict):
                raise ValueError("record_not_object")
            if any(str(key).lower() in {"seed", "mnemonic", "private_key", "privkey", "xprv", "wif"} for key in row):
                raise ValueError("private_material_field_rejected")
            outpoint = _outpoint(row)
            if outpoint and outpoints[outpoint] > 1:
                raise ValueError("duplicate_outpoint")
            if "reused" in row and type(row["reused"]) is not bool:
                raise ValueError("invalid_reuse_metadata")
            record["reused_reported"] = row.get("reused")
            info = classify(script_bytes(row.get("scriptPubKey")))
            record["local_commitments"] = local_commitments(row, info)
            record.update(script_type=info.kind, assessment=info.assessment)
        except ValueError as exc:
            record["input_error"] = str(exc)  # internal fixed messages only
            info = None
        records.append(record)
        parsed.append(info)
    visible = defaultdict(set)
    for record, info in zip(records, parsed):
        if info:
            for key in info.keys:
                visible[hash160(key)].add(record["record_id"])
    for record, info in zip(records, parsed):
        if info and info.key_hash:
            sources = sorted(visible.get(info.key_hash, ()))
            if sources:
                record.update(assessment="key_linked", linked_records=sources[:MAX_LINKS], matching_output_count=len(sources))
        state = record["assessment"]
        record["evidence"] = EXPLANATIONS[state]
        record["follow_up"] = FOLLOW_UP[state]
    counts = Counter(item["assessment"] for item in records)
    return {
        "schema_version": 1, "report_type": "bitcoin_exposure", "tool": "PQ Readiness Radar / Bitcoin Exposure Lens",
        "tool_version": __version__,
        "scope": "Supplied output scripts only. No node connection, chain-history verification, balance analysis, signing or fund movement.",
        "coverage": {"input_records": len(rows), "analyzed_records": len(rows) - counts["invalid"],
                     "incomplete": bool(counts["unsupported"] or counts["invalid"])},
        "summary": {"total": len(rows), **{state: counts[state] for state in STATES},
                    "reuse_reported": sum(r["reused_reported"] is True for r in records)},
        "records": records,
        "privacy": "Reports omit addresses, transaction IDs, amounts, labels, descriptors, scripts, key bytes and input paths. Record indexes refer to the local input array; the report is not guaranteed anonymous.",
        "limitations": ["No category means quantum-safe, compromised or recommended to move funds.",
                        "The export is not authenticated against a blockchain or a wallet; counts describe supplied records, not verified holdings.",
                        "Cross-output links cover exact SEC key encodings in P2PK and canonical bare multisig, not alternate encodings, Taproot-derived encodings or historical spends.",
                        "Locally supplied redeem/witness scripts are commitment-checked but do not feed the public-key index. No complete Script interpreter is included.",
                        "Bitcoin Core safe is a spending-policy flag, not a post-quantum verdict. reused is reported metadata, not independently verified history.",
                        "Only the first eight matching source records are listed per output; matching_output_count retains the full count."],
        "references": REFERENCES,
    }


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON object keys are not accepted")
        result[key] = value
    return result


def _invalid_constant(_):
    raise ValueError("Non-finite JSON constants are not accepted")


def load_json(path, max_bytes=MAX_EXPORT_BYTES):
    """Read bounded regular-file JSON without echoing input values in errors."""
    path = Path(path)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("Input must be a regular file, not a symlink or device")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > max_bytes:
            raise ValueError("Input is not a bounded regular file")
        data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("Input exceeds byte limit")
    try:
        rows = json.loads(data.decode("utf-8-sig"), object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("Invalid or excessively nested JSON") from exc
    return rows


def load_outputs(path):
    return analyze_outputs(load_json(path))

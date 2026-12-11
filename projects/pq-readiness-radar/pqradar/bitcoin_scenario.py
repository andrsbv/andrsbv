"""Counterfactual public-key disclosure, kept separate from observed evidence."""
from collections import defaultdict

from . import __version__
from .bitcoin import (
    FIELD_PRIME, HEX, MAX_LINKS, analyze_outputs, classify, hash160,
    load_json, script_bytes, valid_sec,
)

MAX_KEYS = 64
MAX_KEY_FILE_BYTES = 16384


def equivalent_encoding(key):
    """The other SEC encoding of the SAME validated public point, not -P."""
    if not valid_sec(key):
        raise ValueError("Invalid SEC public key")
    x = key[1:33]
    if len(key) == 65:
        return bytes([2 + (key[-1] & 1)]) + x
    x_int = int.from_bytes(x, "big")
    y = pow((pow(x_int, 3, FIELD_PRIME) + 7) % FIELD_PRIME,
            (FIELD_PRIME + 1) // 4, FIELD_PRIME)
    if (y & 1) != (key[0] & 1):
        y = FIELD_PRIME - y
    return b"\x04" + x + y.to_bytes(32, "big")


def _candidates(values):
    if not isinstance(values, list) or len(values) > MAX_KEYS:
        raise ValueError("Expected an array of at most 64 public SEC keys")
    unique = {}
    for index, value in enumerate(values):
        if not isinstance(value, str) or len(value) not in (66, 130) or not HEX.fullmatch(value):
            raise ValueError("Expected a hexadecimal public SEC key")
        key = bytes.fromhex(value)
        if not valid_sec(key):
            raise ValueError("Invalid SEC public key")
        if key not in unique:
            unique[key] = {"candidate_id": f"key-{len(unique) + 1:04d}",
                           "input_indexes": [], "matching_records": 0,
                           "newly_linkable_records": 0}
        unique[key]["input_indexes"].append(index)
    return unique


def analyze_scenario(rows, public_keys, *, include_equivalent_encodings=False):
    """Compare one inventory with an explicit assumption; never merge it as fact.

    Counts refer to supplied records, not balances or distinct holdings. Match
    both SEC encodings only when requested, retaining exact/derived provenance.
    """
    candidates = _candidates(public_keys)
    baseline = analyze_outputs(rows)
    index = defaultdict(dict)
    for key, candidate in candidates.items():
        cid = candidate["candidate_id"]
        index[hash160(key)][cid] = "exact_sec"
        if include_equivalent_encodings:
            other = equivalent_encoding(key)
            index[hash160(other)].setdefault(cid, "equivalent_sec")
    records = []
    by_id = {c["candidate_id"]: c for c in candidates.values()}
    for source, original in zip(rows, baseline["records"]):
        # The baseline has already rejected duplicates, private fields and
        # invalid local commitments. Such rows must never feed a scenario.
        state = original["assessment"]
        matches = {}
        if state in ("commitment_only", "key_linked"):
            info = classify(script_bytes(source["scriptPubKey"]))
            matches = index.get(info.key_hash, {})
        newly_linkable = state == "commitment_only" and bool(matches)
        change = ("new_key_link" if newly_linkable else "unresolved" if state in
                  ("invalid", "unsupported", "script_policy_unknown") else "no_new_link")
        links = [{"candidate_id": cid, "match_kind": kind} for cid, kind in sorted(matches.items())]
        for cid in matches:
            by_id[cid]["matching_records"] += 1
            by_id[cid]["newly_linkable_records"] += int(newly_linkable)
        records.append({**original, "baseline_assessment": state, "change": change,
                        "scenario_assessment": "scenario_key_linked" if newly_linkable else state,
                        "scenario_matches": links[:MAX_LINKS], "matching_candidate_count": len(links)})
    new_count = sum(r["change"] == "new_key_link" for r in records)
    unresolved = sum(r["change"] == "unresolved" for r in records)
    return {
        "schema_version": 1, "report_type": "bitcoin_key_reveal_scenario",
        "tool": "PQ Readiness Radar / Key-Reveal Lab", "tool_version": __version__,
        "scope": "Counterfactual disclosure of supplied public SEC keys against one local output inventory. No chain history, signing, network access or fund movement.",
        "assumption": {"public_keys_supplied": len(public_keys), "unique_encodings": len(candidates),
                       "include_equivalent_encodings": bool(include_equivalent_encodings),
                       "provenance": "User-supplied scenario assumptions; not verified public disclosures."},
        "coverage": dict(baseline["coverage"]),
        "baseline_summary": dict(baseline["summary"]),
        "summary": {"total": len(records), "newly_linkable": new_count,
                    "already_visible": baseline["summary"]["key_visible"],
                    "already_linked": baseline["summary"]["key_linked"],
                    "unchanged": len(records) - new_count - unresolved,
                    "unresolved": unresolved},
        "candidates": list(candidates.values()), "records": records,
        "privacy": baseline["privacy"],
        "limitations": [
            "A new link is a conditional HASH160 match, not proof of key disclosure, ownership, spendability or a practical quantum attack.",
            "The baseline remains unchanged. No match means no new link in this model, never quantum-safe.",
            "Only direct P2PKH/P2WPKH key hashes are queried. Wrapped scripts, historical spends and Taproot key derivation are outside this scenario.",
            "Equivalent encodings, when enabled, represent the same validated curve point. Exact and derived matches remain distinct; the negative point is not inferred.",
            "Matches do not validate signatures or relay policy. In particular, uncompressed SegWit keys have policy restrictions.",
            "Candidate IDs and record indexes are positional within these inputs, not stable cross-export identities. Duplicate encodings are grouped; both encodings of a point remain separate candidates if both are supplied.",
            "At most eight candidate links are shown per record; matching_candidate_count and candidate totals retain full counts.",
        ] + ["Inventory baseline: " + item for item in baseline["limitations"]],
        "references": baseline["references"],
    }


def load_scenario(inventory_path, keys_path, *, include_equivalent_encodings=False):
    return analyze_scenario(load_json(inventory_path), load_json(keys_path, MAX_KEY_FILE_BYTES),
                            include_equivalent_encodings=include_equivalent_encodings)

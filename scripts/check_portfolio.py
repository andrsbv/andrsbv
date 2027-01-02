"""Open the portfolio as local files and verify the published entry points in Chrome."""
import csv
from hashlib import sha256
from urllib.parse import parse_qs, urlsplit
import json
from pathlib import Path
from statistics import median
from itertools import product
import shutil

from playwright.sync_api import sync_playwright, expect

from nvidia_previews import connector_cases, histogram_pair
from ssm_preview import cases as ssm_cases, sync as sync_ssm

HOME = (Path(__file__).resolve().parents[1] / "index.html").as_uri()
STUDIES = Path(__file__).resolve().parents[1] / "projects/numerical-checks"


def check_pairs():
    with (STUDIES / "domains.csv").open(encoding="ascii") as stream:
        pairs = list(csv.DictReader(stream))
    with (STUDIES / "assignments.csv").open(encoding="ascii") as stream:
        original = list(csv.DictReader(stream))
    assert len(pairs) == 325
    for pair, fixed in zip(pairs, original, strict=True):
        for key in ("family", "exponent", "count", "probes"):
            assert pair[key] == fixed[key]
        assert pair["shared"] == pair["fixed_base"] == fixed["main_below"]
        assert int(pair["auto_base"]) == int(pair["shared"]) + int(pair["auto_only"])
        assert pair["fixed_only"] == pair["fixed_pr296"] == pair["auto_pr296"] == "0"
        if pair["family"] != "off_grid":
            assert pair["auto_only"] == pair["just_below_max"]
        else:
            assert pair["just_below_max"] == "0"
    for key, total in (("probes", 36166), ("max_is_cut", 260), ("fixed_base", 2527),
                       ("auto_base", 2810), ("auto_only", 283), ("just_below_max", 125)):
        assert sum(int(r[key]) for r in pairs) == total, key


def check_ssm(page):
    page.goto(HOME + "#ssm")
    page.locator("#ssm .primary").click()
    expect(page.locator("#note")).to_contain_text("Only BoringSSL")
    expect(page.locator("tbody th")).to_have_text(["BoringSSL", "OpenSSL", "Go"])
    cases = ssm_cases()
    assert len(cases) == 20
    for key, data in cases.items():
        for name, value in zip(("go", "client", "peer"), key.split("/"), strict=True):
            page.locator(f'input[name="{name}"][value="{value}"]').check()
        sizes = data["sizes"]
        expect(page.locator(".chart b")).to_have_text([f"{n:,} B" for n in sizes])
        expect(page.locator("#delta")).to_have_text(f"+{sizes[1]-sizes[0]:,} B")
        lengths = page.locator(".bar i").evaluate_all("els => els.map(e => e.getBoundingClientRect().width)")
        assert abs(lengths[0] / lengths[1] - sizes[0] / sizes[1]) < 0.002
        cells = [cell for lib in ("boringssl", "openssl", "go") for cell in data[lib]]
        expect(page.locator("tbody td b")).to_have_text([group for group, _ in cells])
        expect(page.locator("tbody td small")).to_have_text(
            ["1 ClientHello" if n == 1 else "2 ClientHellos" for _, n in cells])
        expect(page.locator('td[data-retry="true"]')).to_have_count(sum(n == 2 for _, n in cells))
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.reload()
    expect(page.locator('input[name=peer][value=p384]')).to_be_checked()
    expect(page.locator('input[name=client][value=ssmcli]')).to_be_checked()
    expect(page.locator("tbody td b").first).to_have_text("P-384")
    page.evaluate('location.hash = "go=1.26.6&client=plugin&peer=p-first"')
    expect(page.locator("#note")).to_contain_text("Only BoringSSL")
    expect(page.locator("tbody td small")).to_have_text(["2 ClientHellos"] + ["1 ClientHello"] * 5)
    page.evaluate('location.hash = "go=unknown&client=unknown&peer=unknown"')
    expect(page.locator('input[name=peer][value=x-first]')).to_be_checked()
    expect(page.locator("tbody td b").first).to_have_text("X25519")


def check_alloydb(page):
    with (STUDIES.parent / "alloydb-tls/providers.csv").open(encoding="ascii") as f:
        cases = list(csv.DictReader(f))
    assert len(cases) == len({(r["java"], r["mode"]) for r in cases}) == 24
    page.goto(HOME + "#ssm")
    page.locator('#ssm a[href^="demos/alloydb-tls.html"]').click()
    for mode in ("AUTO", "JDK", "CONSCRYPT"):
        page.locator(f'label:has(input[value="{mode}"])').click()
        rows = [r for r in cases if r["mode"] == mode]
        assert len(rows) == 8
        expected = []
        for r in rows:
            assert r["before_handshake"] == r["after_handshake"]
            outcome = "Pass" if r["before_handshake"] == "TLSv1.3" else "Fail"
            expected.append([r["java"], r["before_provider"], r["after_provider"], outcome])
        assert page.locator("#results tr").evaluate_all(
            "(rows) => rows.map(r => Array.from(r.cells, c => c.textContent))") == expected
        expect(page.locator("#summary")).to_have_text(
            f"{sum(row[-1] == 'Pass' for row in expected)} / 8 on each revision")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def check_mlkem(page):
    """Exercise every ordered pair and compare the two messages with the CSV."""
    path = STUDIES.parent / "mlkem-interop/results.csv"
    with path.open(encoding="ascii") as stream:
        cases = list(csv.DictReader(stream))
    names = ["Go", "CIRCL", "BoringSSL", "AWS-LC", "OpenSSL"]
    expected = set(product(("768", "1024"), names, names))
    assert len(cases) == len(expected)
    assert {(r["level"], r["owner"], r["sender"]) for r in cases} == expected
    page.goto(HOME + "#mlkem")
    page.locator('#mlkem a[href^="demos/mlkem-interop.html"]').click()
    assert page.locator("#record").text_content().strip() == path.read_text(encoding="ascii").strip()
    assert page.locator('a[download]').get_attribute('href') == "../projects/mlkem-interop/results.csv"
    for level, sizes in (("768", (1184, 1088)), ("1024", (1568, 1568))):
        page.locator(f'label:has(input[value="{level}"])').click()
        expect(page.locator("#summary")).to_have_text("640 / 640 across libraries")
        for case in (r for r in cases if r["level"] == level):
            a, b = case["owner"], case["sender"]
            assert case["trials"] == case["matches"] == "32"
            assert (int(case["public_bytes"]), int(case["ciphertext_bytes"])) == sizes
            button = page.locator("#matrix tr").nth(names.index(a)).locator("button").nth(names.index(b))
            button.click()
            expect(button).to_have_attribute("aria-pressed", "true")
            expect(page.locator("#owner")).to_have_text(a)
            expect(page.locator("#sender")).to_have_text(b)
            expect(page.locator("#pk")).to_have_text(f"{sizes[0]:,} B")
            expect(page.locator("#ct")).to_have_text(f"{sizes[1]:,} B")
            expect(page.locator("#bytes")).to_have_text(f"{sum(sizes):,} B")
            kind = "control" if a == b else "cross-library"
            expect(page.locator("#result")).to_have_text(f"32 / 32 {kind} matches")
            assert page.locator("#swap").is_disabled() == (a == b)
        page.locator("#matrix tr").nth(2).locator("button").nth(3).click()
        page.locator("#swap").click()
        expect(page.locator("#owner")).to_have_text("AWS-LC")
        expect(page.locator("#sender")).to_have_text("BoringSSL")
        expect(page.locator("#detail")).to_contain_text("864 B less" if level == "768" else "864 B more")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def check_tls_groups(page):
    page.goto(HOME + "#tls-groups")
    expect(page.locator("#zuulTitle")).to_be_in_viewport()
    expect(page.locator("#zuulGroup")).to_have_text("X25519MLKEM768")
    expect(page.locator("#zuulLab tbody td:last-child")).to_have_text(
        ["No event", "No event", "unknown", "X25519MLKEM768"])
    for pr in (2238, 2250, 2252):
        expect(page.locator(f'#tls-groups a[href="https://github.com/Netflix/zuul/pull/{pr}"]')).to_have_count(1)

    rows = []
    for version in ("1.26.6", "1.27.5"):
        with (STUDIES.parent / "ssm-hybrid-tls/zuul" / f"go{version}.csv").open(encoding="ascii") as f:
            rows.extend(csv.DictReader(f))
    assert len(rows) == 128 and sum(int(r["trials"]) for r in rows) == 640
    assert sum(int(r["trials"]) for r in rows if r["negotiated"] == "X25519MLKEM768") == 160
    for client in ("base", "patched"):
        page.select_option("#zuulClient", client)
        for factory in ("zuul", "netty"):
            page.select_option("#zuulFactory", factory)
            for auth in ("NONE", "OPTIONAL"):
                page.select_option("#zuulCert", auth)
                case = [r for r in rows if (r["build"], r["factory"], r["auth"]) == (client, factory, auth)]
                group = "X25519MLKEM768" if (client, factory) == ("patched", "netty") else "X25519"
                assert len(case) == 16 and {r["negotiated"] for r in case} == {group}
                expect(page.locator("#zuulTotal")).to_have_text("All 80 connections negotiated")
                expect(page.locator("#zuulGroup")).to_have_text(group)
                cells = []
                for handler in ("original", "group", "optional", "both"):
                    part = [r for r in case if r["handler"] == handler]
                    count = sum(int(r["events"]) * int(r["trials"]) for r in part)
                    tag = group if handler in ("group", "both") else "unknown"
                    if auth == "OPTIONAL" and handler in ("original", "group"):
                        tag = ""
                    assert len(part) == 4 and {r["tag"] for r in part} == {tag}
                    assert count == (20 if tag else 0)
                    cells.extend([f"{count}/20", tag or "No event"])
                expect(page.locator("#zuulLab tbody td")).to_have_text(cells)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def check_quic(page, width):
    page.goto(HOME + "#quic")
    expect(page.locator('#quic .actions a[href$="/issues/3493#issuecomment-8248248483"]')).to_be_visible()
    with (STUDIES.parent / "quic-ml-dsa/results.csv").open(encoding="ascii") as stream:
        trials = list(csv.DictReader(stream))
    assert len(trials) == 1280
    table = page.locator("#quicLab td")
    swap = page.locator("#qSwap")
    expect(table).to_have_text(["40 ms", "20 ms", "40 ms", "20 ms"])
    swap.press("Enter")
    expect(table).to_have_text(["20 ms", "20 ms", "40 ms", "40 ms"])
    expect(page.locator("#qScore")).to_contain_text("ML-DSA-65 → P-256")
    swap.click()

    def byte_range(values):
        lo, hi = min(values), max(values)
        return (f"{lo:,}" if lo == hi else f"{lo:,}–{hi:,}") + " B"

    algorithms = ("P-256", "ML-DSA-44", "ML-DSA-65", "ML-DSA-87")
    variants = product(algorithms, algorithms, ("X25519", "X25519MLKEM768"), ("20", "80"))
    if width != 1366:
        variants = [("ML-DSA-87", "ML-DSA-87", "X25519MLKEM768", "80"),
                    ("P-256", "ML-DSA-65", "X25519MLKEM768", "20")]
    for ca, leaf, group, rtt in variants:
        for field, value in zip(("qIssuer", "qLeaf", "qGroup", "qRTT"), (ca, leaf, group, rtt)):
            page.locator("#" + field).select_option(value)
        assert swap.is_disabled() == (ca == leaf)
        expected, sizes = [], []
        for chain in ("direct", "intermediate"):
            rows = [r for r in trials if (r["issuer"], r["leaf"], r["group"], r["rtt_ms"], r["chain"])
                    == (ca, leaf, group, rtt, chain)]
            sizes.append(" + ".join(byte_range([int(r[k]) for r in rows])
                                   for k in ("der_bytes", "signature_bytes")))
            for initial in ("1200", "1280"):
                times = [int(r["dial_us"]) for r in rows if r["initial_size"] == initial]
                assert len(times) == 5
                expected.append(f"{median(times) / 1000:g} ms")
        expect(table).to_have_text(expected)
        expect(page.locator(".qLabel span")).to_have_text(sizes)
        assert page.locator("#quicLab").evaluate(
            "node => [...node.querySelectorAll('th,td,.qTrack')].every(el => el.scrollWidth <= el.clientWidth + 1)")


def check_browser_signatures(page):
    page.goto(HOME + "#jwt-browser")
    expect(page.locator('#jwt-browser a[href$="/issues/304#issuecomment-8248248685"]')).to_be_visible()
    expect(page.locator('#certificates a[href$="/pull/33"]')).to_have_count(1)
    with (STUDIES.parent / "jwt-browser/results.csv").open(encoding="ascii") as f:
        rows = list(csv.DictReader(f))
    expected = []
    for alg in ("Ed25519", "ML-DSA-44", "ML-DSA-65", "ML-DSA-87"):
        for version in ("143", "158"):
            pair = [r for r in rows if r["algorithm"] == alg and r["chromium"].split(".")[0] == version]
            assert sorted(r["mode"] for r in pair) == ["dev", "preview"]
            passed = sum(int(r["verified"]) for r in pair)
            pending = sum(int(r["unsupported"]) for r in pair)
            assert passed + pending == 10 and pending in (0, 10)
            expected.append("N/A" if pending else f"{passed}/10")
    recorded = page.locator("#jwtLab tbody td:not(:last-child)")
    live = page.locator("#jwtLab tbody td:last-child")
    expect(recorded).to_have_text(expected)
    expect(live).to_have_text(["—"] * 4)
    page.locator("#jwtTry").press("Enter")
    expect(page.locator("#jwtReport")).to_contain_text("of 4 signatures verified locally")
    results = live.all_text_contents()
    assert results[0] == "Verified" and set(results) <= {"Verified", "N/A"}, results
    expect(recorded).to_have_text(expected)
    assert page.locator("#jwtLab").evaluate(
        "node => [...node.querySelectorAll('th,td')].every(el => el.scrollWidth <= el.clientWidth + 1)")


def check_certificates(page):
    """Compare each matrix cell and every selected pair against the recorded trials."""
    page.goto(HOME + "#certificates")
    expect(page.locator("#certTitle")).to_be_in_viewport()
    expect(page.locator('#certificates a[href="https://github.com/cloudflare/cfssl/pull/1492"]')).to_have_count(1)
    with (STUDIES.parent / "issuer-matrix/results.csv").open(encoding="ascii") as f:
        rows = list(csv.DictReader(f))
    records = {(r["issuer"], r["subject"], r["reader"]): r for r in rows}
    assert len(rows) == len(records) == 64 and sum(int(r["trials"]) for r in rows) == 320
    labels = {"ecdsa": "P-256", "mldsa44": "ML-DSA-44", "mldsa65": "ML-DSA-65", "mldsa87": "ML-DSA-87"}
    readers = ["ct-go", "go1.26.6", "go1.27.5", "openssl3.5.10"]
    checks = ("path_ok", "key_ok", "both_ok")
    buttons = page.locator("#certGrid button")
    expect(buttons).to_have_count(16)
    expect(page.locator("#certPair")).to_have_text("P-256 → ML-DSA-65")
    expect(page.locator("#certNote")).to_contain_text("returned no public key")
    page.click("#swapCert")
    expect(page.locator("#certPair")).to_have_text("ML-DSA-65 → P-256")
    expect(page.locator("#certNote")).to_contain_text("reproduced all five leaf keys")
    expect(page.locator("#readerCounts tr[data-picked] td")).to_have_text(["0/5", "5/5", "0/5"])
    for reader in readers:
        page.select_option("#certReader", reader)
        expected = []
        for ca in labels:
            for leaf in labels:
                item = records[ca, leaf, reader]
                passing = [item[field] == item["trials"] for field in checks]
                expected.append("Both" if passing[2] else "Path" if passing[0] else "Key" if passing[1] else "Neither")
        expect(buttons).to_have_text(expected)
        expect(page.locator("#readerCounts tr[data-picked] th")).to_have_text(
            page.locator("#certReader option:checked").inner_text())
    page.select_option("#certReader", "ct-go")
    for i, ca in enumerate(labels):
        for j, leaf in enumerate(labels):
            button = buttons.nth(4 * i + j)
            button.click()
            expect(button).to_have_attribute("aria-pressed", "true")
            expect(page.locator('#certGrid [aria-pressed="true"]')).to_have_count(1)
            expect(page.locator("#certPair")).to_have_text(f"{labels[ca]} → {labels[leaf]}")
            assert page.locator("#swapCert").is_disabled() == (ca == leaf)
            cells = []
            for name in readers:
                row = records[ca, leaf, name]
                cells.extend(f"{row[field]}/{row['trials']}" for field in checks)
            expect(page.locator("#readerCounts td")).to_have_text(cells)
    assert page.locator("#issuerLab").evaluate(
        "el => [...el.querySelectorAll('th,td,button')].every(x => x.scrollWidth <= x.clientWidth + 1)")


def check_keys(page):
    """Compare every reader and file in the explorer with the measured rows."""
    root = STUDIES.parent / "pq-key-interop"
    with (root / "roundtrips.csv").open(encoding="ascii") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 40
    with (root / "boringssl.csv").open(encoding="ascii") as stream:
        checks = list(csv.DictReader(stream))
    for family in ("mldsa", "mlkem"):
        assert sum(int(r["passed"]) for r in checks
                   if r["algorithm"].startswith(family) and r["private_form"] == "Seed") == 240
    page.goto(HOME + "#keys")
    expect(page.locator('#ssm a[href$="/pull/173"]')).to_have_count(1)
    expect(page.locator("#keyLab tbody th")).to_have_text(
        ["Original file", "OpenSSL CLI", "Node.js", "OpenSSL seed only"])
    sizes = page.locator("#keyLab .keyFile b")
    expect(sizes).to_have_text(["86 B", "2,498 B", "86 B", "86 B"])
    labels = {"Seed": "Seed only", "Both": "Seed + expanded",
              "Expanded": "Expanded only", "no output": "No output"}
    states = {"match": "Match", "seed required": "Seed required", "decode error": "Decode error",
              "SPKI export unavailable": "No SPKI", "": "No file"}
    buttons = page.locator("#keyLab .studyControls button")
    expect(buttons).to_have_text(["BoringSSL", "AWS-LC", "OpenSSL"])
    for algorithm in ("mlkem768", "mlkem1024", "mldsa65", "mldsa87"):
        page.select_option("#keyAlgorithm", algorithm)
        data = [r for r in rows if r["algorithm"] == algorithm]
        forms = list(dict.fromkeys(r["input"] for r in data))
        expect(page.locator("#keyForm option")).to_have_text([labels[f] for f in forms])
        if "Expanded" not in forms:
            expect(page.locator("#keyForm")).to_have_value("Seed")
        for form in forms:
            page.select_option("#keyForm", form)
            case = [r for r in data if r["input"] == form]
            assert [r["writer"] for r in case] == [
                "original", "openssl-default", "node-pkcs8", "openssl-seed-only"]
            values = [int(r["bytes"] or 0) for r in case]
            expect(sizes).to_have_text([f"{n:,} B" if n else "" for n in values])
            expect(page.locator("#keyLab .keyFile span")).to_have_text([labels[r["output"]] for r in case])
            bars = page.locator("#keyLab .keyTrack").evaluate_all(
                "els => els.map(e => e.hidden ? 0 : e.firstElementChild.offsetWidth / e.offsetWidth)")
            for fraction, n in zip(bars, values, strict=True):
                assert abs(fraction - n / max(values)) < .012
            for i, lib in enumerate(("boringssl", "aws-lc", "openssl")):
                buttons.nth(i).click()
                expect(buttons.nth(i)).to_have_attribute("aria-pressed", "true")
                expect(page.locator("#keyLab tbody td:last-child")).to_have_text([states[r[lib]] for r in case])
                if case[0][lib] == "SPKI export unavailable":
                    expect(page.locator("#keyNote")).to_contain_text("AWS-LC imported the expanded key")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def check_security(page):
    expect(page.locator("#poolingExample")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/pooling.html?source=illinois&code=010000")
    expect(page.locator('#jws a[href$="/pull/229"]')).to_be_visible()
    with (STUDIES.parent / "jws-tests/results.csv").open(encoding="ascii") as stream:
        fixtures = list(csv.DictReader(stream))
    jws_buttons = page.locator("#jwsLab .studyControls button")
    for i, condition in enumerate(("unchanged", "other_key", "other_audience")):
        jws_buttons.nth(i).press("Enter")
        expect(jws_buttons.nth(i)).to_have_attribute("aria-pressed", "true")
        expected = []
        for family in ("promotional", "introductory", "advanced"):
            for rev in ("original", "proposed"):
                cases = [r for r in fixtures if r["tests"] == rev and r["case"].startswith("test_"+family)]
                detected = sum(r[condition] != "pass" for r in cases)
                expected.append(f"{detected} / {len(cases)}")
        expect(page.locator("#jwsLab td")).to_have_text(expected)
        expect(page.locator("#jwsScore")).to_contain_text(
            ["All seven", "2 of 7 original", "5 of 7 original"][i])
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    jws_buttons.nth(1).click()

    root = STUDIES.parent / "security-interop"
    buttons = page.locator("#tlsLab .studyControls button")
    for revision, expected in (("before", 15), ("after", 20)):
        with (root / f"{revision}.csv").open(encoding="ascii") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 20
        assert all(r["connected"] == "true" for r in rows)
        assert sum(r["groups"] == "X25519MLKEM768" for r in rows) == 4
        for r in rows:
            absent = r["auth"] == "OPTIONAL" and r["client_cert"] == "false"
            counted = revision == "after" or not absent
            assert r["events"] == str(int(counted))
            assert r["metadata"] == str(counted).lower()
        button = buttons.nth(int(revision == "after"))
        button.press("Enter")
        expect(button).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#tlsScore")).to_have_text(f"{expected} of 20 counted")
        cells = page.locator("#tlsTable td")
        assert cells.evaluate_all("els => els.map(e => e.dataset.count)") == [
            r["events"] for i in range(4) for r in rows[i::4]
        ]
        expect(page.locator('#tlsTable td[aria-label="Missing"]')).to_have_count(20 - expected)
    buttons.first.click()

    with (root / "interop.csv").open(encoding="ascii") as stream:
        measurements = list(csv.DictReader(stream))
    assert len(measurements) == 26
    assert sum(int(r["openssl_to_pqcrypto"]) + int(r["pqcrypto_to_openssl"]) for r in measurements) == 1600
    variants = list(dict.fromkeys(r["algorithm"] for r in measurements))
    assert len(variants) == 5
    for name in variants:
        page.select_option("#pqVariant", name)
        records = [r for r in measurements if r["algorithm"] == name]
        total = 200 if "DSA" in name else 100
        for direction in ("openssl_to_pqcrypto", "pqcrypto_to_openssl"):
            assert sum(int(r[direction]) for r in records) == total
        expect(page.locator("#wireKind")).to_have_text("Signature" if "DSA" in name else "Ciphertext")
        expect(page.locator("#pqScore")).to_contain_text(f"{total} passed")
        fields = ("public_key_bytes", "signature_or_ciphertext_bytes")
        sizes = [int(records[0][field]) for field in fields]
        expect(page.locator("#bytePlot b")).to_have_text([f"{n:,} B" for n in sizes])
        bars = page.locator("#bytePlot i").evaluate_all("els => els.map(e => e.getBoundingClientRect().width)")
        assert all(bars) and abs(bars[0] / bars[1] - sizes[0] / sizes[1]) < 0.01
    page.select_option("#pqVariant", variants[0])


def check_nvidia(page):
    with (STUDIES.parent / "nvidia-checks/tls.csv").open(encoding="ascii") as stream:
        rows = list(csv.DictReader(stream))
    indexed = {(r["connector"], r["input"]): r for r in rows}
    assert len(rows) == len(indexed) == 94
    select = page.locator("#nvInput")
    expect(select.locator("option:checked")).to_have_text("'on'")
    expect(select.locator("option")).to_have_count(47)
    labels = list(dict.fromkeys(r["input"] for r in rows))
    for label in labels:
        select.select_option(label=label.replace(" ", "·"))
        expected = []
        for connector in ("clickhouse", "heavydb"):
            r = indexed[connector, label]
            expected.extend([r["base"], r["review"]])
        expect(page.locator("#nvLab td")).to_have_text(expected)
        expect(page.locator('#nvLab td[data-result="missed"]')).to_have_count(
            sum(r["base"] != r["expected"] for r in rows if r["input"] == label))
    select.select_option(label="'on'")
    expect(page.locator("#nvScore")).to_contain_text("HeavyDB")
    page.locator("#nvflare summary").click()
    expect(page.locator('#nvflare a[href$="6081#issuecomment-8059488500"]')).to_be_visible()
    for i in (1, 0):
        button = page.locator("#edgeLab button").nth(i)
        button.press("Enter")
        expect(button).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#edgeLab td")).to_have_text(["−∞" if i else "0.0", "−∞"])
        expect(page.locator("#edgeCounts")).to_have_text("3 + 2 = 5")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.locator("#nvflare summary").click()


def check_navigation(page):
    expect(page.locator("#pathChoice option")).to_have_count(217)
    expect(page.locator("#pathChoice optgroup").first.locator("option")).to_have_count(6)
    expect(page.locator("#baseTree li")).to_have_count(2)
    expect(page.locator("#patchTree li")).to_have_count(4)
    page.locator("#menuLab button").nth(2).press("Enter")
    expect(page.locator("#menuSummary")).to_contain_text("Both menus show Parent.")
    with (STUDIES.parent / "docs-navigation/paths.csv").open(encoding="ascii") as stream:
        expected = {r["path"]: [r["base"], r["patch"]] for r in csv.DictReader(stream)}
    # Compare every displayed step to the recorded output, independent of list order.
    actual = page.evaluate("""() => {
      const picker = document.getElementById("pathChoice");
      const actions = {Parent:"P", Child:"C", Grandchild:"G", "Expand all":"E", "Collapse all":"X"};
      const paths = {};
      for (const option of picker.options) {
        picker.value = option.value;
        picker.dispatchEvent(new Event("change"));
        let path = "", base = "0", patch = "0";
        for (const button of document.querySelectorAll("#menuLab button")) {
          button.click();
          path += actions[button.lastChild.textContent];
          base += document.querySelectorAll("#baseTree li").length - 1;
          patch += document.querySelectorAll("#patchTree li").length - 1;
        }
        paths[path] = [base, patch];
      }
      return paths;
    }""")
    assert actual == expected
    page.select_option("#pathChoice", "0")


def check_studies(page):
    from math import inf, nextafter

    expect(page.locator("#binLab")).to_be_visible()
    for i, point in enumerate((nextafter(0.9, -inf), 0.9, nextafter(0.9, inf))):
        page.locator("#binLab button").nth(i).click()
        assert float(page.locator("#probeX").text_content()) == point
        for row, counts in [("#rowBefore", [0, 2]), ("#rowAfter", [1, 1] if i == 0 else [0, 2])]:
            values = page.locator(row+" div").evaluate_all("els => els.map(el=>el.childElementCount)")
            assert values == counts
    page.locator("#binLab button").first.click()

    expect(page.locator("#histogram a[href$='#issuecomment-7979121829']")).to_be_visible()
    page.locator("#domains summary").press("Enter")
    controls = page.locator("#domainLab button")
    for mode in (1, 0, 1):
        controls.nth(mode).click()
        expect(controls.nth(mode)).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#rightRange")).to_have_text("[1, 1.2]" if mode else "[0.8, 1]")
        expect(page.locator("#leftRange")).to_have_text("[0.8, 1)" if mode else "[0.6, 0.8)")
        for row, expected in (("#baseDomain", [0, 2]), ("#prDomain", [mode, 2-mode])):
            counts = page.locator(row+" div").evaluate_all("els => els.map(e=>e.childElementCount)")
            assert counts == expected
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.locator("#domains summary").press("Enter")

    with (STUDIES / "odds.csv").open(encoding="ascii") as stream:
        rows = {(int(r["n"]), int(r["swapped"])): r for r in csv.DictReader(stream)}
    for i, n in enumerate([1518500249, 1518500250, 2_000_000_000]):
        page.locator("#ratioLab .studyControls button").nth(i).click()
        for swap in [0, 1]:
            r = rows[n, swap]
            text = page.locator("#signedRatio").text_content().replace("−", "-")
            assert abs(float(text) - float(r["base"])) < 5.1e-8
            assert float(page.locator("#exactRatio").text_content()) == float(r["exact"])
            assert page.locator("#cells td").first.text_content() == f"{n if swap else 2*n:,}"
            expect(page.locator("#ratioNote")).to_contain_text("above" if i else "below")
            page.click("#flip")
    page.locator("#ratioLab .studyControls button").nth(1).click()


def exercise(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: errors.append(r.url) if r.url.startswith(("http:", "https:")) else None)
    page.set_default_timeout(5000)

    def fits():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (width, page.url)
        assert not errors, errors

    def open_demo(name):
        page.goto(HOME)
        page.locator('.index a[href="#six"]').click()
        expect(page.locator("article .experiment")).to_have_count(5)
        expect(page.locator("#probe .lens")).to_be_visible()
        expect(page.locator("#six .try")).to_have_attribute(
            "href", "https://andrsbv.github.io/six-state-boundary/?avg=28&shift=0")
        for selector in ['#six', '#bitcoin', '#actions', '#boundary', '#triage', '#about']:
            assert page.locator(selector).count() == 1
        for link in page.locator('a[href]').all():
            href = link.get_attribute('href')
            if href.startswith('#'):
                assert page.locator(href).count() == 1
        for url in page.locator('a[href], img[src]').evaluate_all(
                "(els) => els.map(el => el.getAttribute('href') || el.getAttribute('src'))"):
            parts = urlsplit(url)
            if not parts.scheme and parts.path:
                asset = Path(__file__).resolve().parents[1] / parts.path
                assert asset.is_file(), url
                assert parse_qs(parts.query)["v"] == [sha256(asset.read_bytes()).hexdigest()[:10]], url
        assert page.evaluate("document.fonts.check('700 30px Jost')")
        fits()
        page.locator(f'.index a[href="#{name}"]').click()
        expect(page.locator("article:visible")).to_have_count(1)
        expect(page.locator("#" + name)).to_be_visible()
        fits()
        page.locator("#" + name + " .try").click()
        page.wait_for_load_state()

    check_ssm(page)
    fits()
    check_alloydb(page)
    fits()
    check_mlkem(page)
    fits()
    check_keys(page)
    fits()
    check_tls_groups(page)
    fits()
    check_certificates(page)
    fits()
    check_quic(page, width)
    fits()
    check_browser_signatures(page)
    fits()
    page.goto(HOME)
    expect(page.locator("#probe")).to_be_visible()
    expect(page.locator("#compareAB")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/atlas.html?pin=0.23,0.28,0.33&seed=8")
    expect(page.locator("#xyPair")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=xy&h=3921&k=1.05095")
    expect(page.locator("#ownCounts")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=local")
    expect(page.locator("#otherBases")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=toronto")
    expect(page.locator("#note")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/basis-checks.pdf")
    expect(page.locator("#optical")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/coincidences.html")
    expect(page.locator("#pinValue")).to_have_text("D = −0.00800")
    page.press("#slide", "End")
    expect(page.locator("#pinValue")).to_have_text("D = +0.01900")
    expect(page.locator("#six .try")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/?avg=28&shift=5")
    lens = page.locator("#probe .lens")
    box = lens.bounding_box()
    lens.click(position={"x": box["width"] / 2, "y": box["height"] / 2})
    expect(page.locator("#pinValue")).to_have_text("D = −0.00800")
    lens.click(position={"x": box["width"] * 290 / 380, "y": box["height"] / 2})
    expect(page.locator("#pinValue")).to_have_text("D = +0.01900")
    page.click("#boundaryPoint")
    expect(page.locator("#six .try")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/?avg=28&shift=edge")
    expect(page.locator("#residualExample")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/residuals.html?source=toronto&omit=ZY")
    check_security(page)
    check_nvidia(page)
    check_navigation(page)
    check_studies(page)
    fits()
    expect(page.locator("#marginalExample")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=toronto&lang=en#marginals")
    expect(page.locator("#precisionExample")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/?avg=28&shift=1.69&tol=0.005#precision")
    expect(page.locator("#pinValue")).to_have_text("D = 0")
    target = urlsplit(page.locator("#sensitivity").get_attribute("href"))
    assert target.fragment == "sensitivity"
    query = parse_qs(target.query)
    assert float(query["m"][0]) == .28
    rates = [.42*(1-float(v)) for v in query["w"][0].split(",")]
    assert abs(sum(rates)-.84)<1e-12
    assert abs(max((1-sum(rates)+v)**2-v*(1-v) for v in rates))<1e-12
    page.press("#slide", "ArrowRight")
    expect(page.locator("#slide")).to_have_value("1.69")
    expect(page.locator("#pinValue")).to_have_text("D = +0.00001")
    page.press("#slide", "Home")
    expect(page.locator("#pinValue")).to_have_text("D = −0.00800")
    fits()

    page.press('.index a[href="#six"]', "ArrowDown")
    expect(page.locator("#bitcoin")).to_be_visible()
    expect(page.locator('.index a[aria-current]')).to_have_attribute("href", "#bitcoin")
    expect(page.locator("#distance")).to_contain_text("5 of 8 bits differ in byte 3")
    expect(page.locator("#binary .different")).to_have_count(10)
    page.locator("#octets button").last.click()
    assert parse_qs(urlsplit(page.locator("#bitcoin .try").get_attribute("href")).query)["byte"] == ["20"]
    page.press('.index a[href="#bitcoin"]', "End")
    expect(page.locator("#triage")).to_be_visible()
    fits()
    page.go_back()
    expect(page.locator("#bitcoin")).to_be_visible()
    page.reload()
    expect(page.locator("#bitcoin")).to_be_visible()
    page.click('.index a[href="#six"]')
    page.click("#six summary")
    expect(page.locator("#ownCounts")).to_be_visible()
    fits()

    page.click('.index a[href="#triage"]')
    page.locator("#parts button").nth(1).click()
    expect(page.locator("#sample .spot")).to_have_text("[credentials-redacted]@")
    page.locator("#parts button").last.click()
    expect(page.locator("#sample .spot")).to_have_text("/[path-redacted]")
    fits()
    page.click('.index a[href="#actions"]')
    page.click('[data-file="review"]')
    assert page.locator("#actions .try").get_attribute("href").endswith("#review/diff")
    page.click("#actions .try")
    expect(page.locator("#route [aria-current] small")).to_have_text("L19")
    expect(page.locator("#outgoing")).to_have_text("relay / title")
    page.goto(HOME + "#boundary")
    expect(page.locator("#four")).to_have_text("99.7%")
    expect(page.locator("#many")).to_have_text("54.7%")
    page.click("#largest")
    expect(page.locator("#four")).to_have_text("98.3%")
    expect(page.locator("#many")).to_have_text("5.9%")
    fits()
    order_target = urlsplit(page.locator("#orderExample").get_attribute("href"))
    assert order_target.fragment == "order" and parse_qs(order_target.query)["us"] == ["10000"]
    page.click("#boundary .try")
    expect(page.locator("#ms")).to_have_value("3.2")
    expect(page.locator("#live0")).to_have_text("98.3%")
    expect(page.locator("#live1")).to_have_text("5.9%")
    page.click("#readingLink")
    expect(page.locator("#ms")).to_have_value("3.2")

    page.click("#orderReset")
    expect(page.locator("#orderTime")).to_have_text("10 ms")
    expect(page.locator("#orderStats")).to_contain_text("0.3340%")
    with page.expect_download() as order_file:
        page.click("#orderDownload")
    orders = json.loads(Path(order_file.value.path()).read_text())
    assert [row["first_start"] for row in orders] == [2, 157]
    assert [row["longest"] for row in orders] == [1, 15]
    share = orders[1]["reference"]
    assert abs(int(share["at_least"]) / int(share["all"]) - .00334022316272) < 1e-13
    assert [row["bursts"] for row in orders] == [3, 224]
    fixed = orders[1]["fixed_bursts"]
    assert abs(int(fixed["at_least"]) / int(fixed["all"]) - 0.0133789624984) < 1e-13
    expect(page.locator("#pairs button")).to_have_count(7)
    for pair, longest in ((3, 14), (6, 7)):
        page.locator("#pairs button").nth(pair).click()
        expect(page.locator("#lane1 button")).to_contain_text(str(longest))
        link = page.locator("#readingLink").get_attribute("href")
        assert parse_qs(urlsplit(link).query)["pair"] == [str(pair)]
        page.goto(link)
        expect(page.locator("#pairs [aria-pressed=true]")).to_contain_text(f"Pair {pair}")
        fits()
    page.click("#reset")
    expect(page.locator("#orderStats")).to_contain_text("1.3379%")
    page.press("#orderSlider", "Home")
    expect(page.locator("#ms")).to_have_value("0")
    expect(page.locator("#orderStats")).to_contain_text("100%")
    fits()

    open_demo("triage")
    expect(page.locator("details[open] strong")).to_have_text("70")
    assert not page.locator("a").count()
    page.click("#order")
    assert page.locator("details").evaluate_all("(els) => els.map(e => +e.dataset.score)") == [70, 5, 0, 0]
    page.click("#hosts")
    expect(page.locator("main.focus-host details[open] [data-host]")).to_have_text("192[.]0[.]2[.]1")
    fits()
    fits()
    page.click("[data-filter=needs_review]")
    expect(page.locator("details:visible")).to_have_count(1)
    page.select_option("select", "embedded_url")
    expect(page.locator("#empty")).to_be_visible()
    page.click("[data-filter=all]")
    expect(page.locator("details:visible")).to_have_count(1)
    page.click("details:visible summary")
    expect(page.locator(".inside:visible")).to_contain_text("Redirect behavior")
    fits()

    open_demo("bitcoin")
    expect(page.locator("#count")).to_contain_text("3 new")
    expect(page.locator("#segments button")).to_have_count(20)
    expect(page.locator("#offset")).to_have_value("3")
    expect(page.locator(".distance").filter(has_text="79 of 160")).to_have_count(1)
    page.locator("#segments button").last.click()
    page.locator(".distance button").first.click()
    expect(page.locator("#offset")).to_have_value("3")
    page.locator("#segments button").last.click()
    expect(page.locator("#offset")).to_have_value("20")
    expect(page.locator("#fieldNote")).to_contain_text("Script offset 22 ")
    fits()
    open_demo("actions")
    expect(page.locator(".add")).to_have_count(3)
    expect(page.locator("#incoming")).to_have_text("inputs.title")
    expect(page.locator("#outgoing")).to_contain_text("TITLE in the environment")
    page.click("[data-mode=split]")
    expect(page.locator(".add")).to_have_count(3)
    expect(page.locator(".spacer")).to_have_count(2)
    fits()
    page.click("#next")
    expect(page.locator("#route [aria-current] small")).to_have_text("L8")
    fits()
    page.click('a[href="composite-risky.html"]')
    expect(page.locator("article")).to_have_count(1)
    fits()
    page.goto(HOME)
    page.click('.index a[href="#actions"]')
    page.click('a[href^="demos/workflow-trust-auditor.html?"]')
    expect(page.locator("article")).to_have_count(7)
    expect(page.locator("#files button")).to_have_count(3)
    page.locator("#files button").filter(has_text="relay.yml").click()
    expect(page.locator("article:visible")).to_have_count(1)
    page.click("#nextPending")
    expect(page.locator("article:visible")).to_be_focused()
    fits()

    open_demo("boundary")
    a, b = page.locator("#run0"), page.locator("#run1")
    expect(a).to_contain_text("3 / 1,000")
    expect(b).to_contain_text("453 / 1,000")
    fits()
    expect(page.locator("#legend0")).to_contain_text("4 clients")
    expect(page.locator("#legend1")).to_contain_text("24 clients")
    page.click("[data-floor='99']")
    expect(page.locator(".ticks span").last).to_have_text("99%")
    expect(page.locator("#dot1")).to_be_hidden()
    expect(page.locator("#dot0")).to_be_visible()
    expect(page.locator("#scaleInfo")).to_have_text("B below 99%")
    expect(page.locator("#ms")).to_have_value("10")
    page.click("#nextSample")
    assert float(page.locator("#ms").input_value()) > 10
    page.click("#prevSample")
    assert float(page.locator("#ms").input_value()) <= 10
    page.click("[data-floor='95']")
    expect(page.locator(".ticks span").last).to_have_text("95%")
    fits()
    page.click("#reset")
    expect(page.locator(".ticks span").last).to_have_text("0%")
    expect(page.locator("#solution")).to_have_text("20.518 ms")
    page.click("#useLimit")
    expect(page.locator("#ms")).to_have_value("20.518")
    expect(page.locator("#outcome")).to_contain_text("Within limit")
    page.click("#under")
    expect(page.locator("#ms")).to_have_value("20.517")
    expect(page.locator("#lane1 output")).to_contain_text("#164")
    expect(page.locator("#outcome")).to_contain_text("Limit exceeded")
    page.fill("#streakLimit", "0")
    page.press("#streakLimit", "Tab")
    page.click("#useLimit")
    expect(page.locator("#ms")).to_have_value("59.793")
    page.fill("#streakLimit", "1000")
    page.press("#streakLimit", "Tab")
    expect(page.locator("#under")).to_be_disabled()
    fits()
    page.click("#reset")
    expect(page.locator("#lane1 button")).to_contain_text("15")
    page.click("#lane1 button")
    expect(page.locator("#lane1 output")).to_contain_text("#157")
    page.press("#lane1 canvas", "ArrowRight")
    expect(page.locator("#lane1 output")).to_contain_text("#158")
    page.press("#lane1 canvas", "End")
    expect(page.locator("#lane1 output")).to_contain_text("#1,000")
    page.click("[data-cover=p95]")
    expect(page.locator("#ms")).to_have_value("21.51")
    page.click("[data-cover=p99]")
    expect(page.locator("#ms")).to_have_value("30.32")
    expect(page.locator("#full")).to_be_checked()
    page.click("#reset")
    page.fill("#ms", "5")
    page.press("#ms", "Tab")
    expect(a).to_contain_text("10 / 1,000")
    expect(b).to_contain_text("841 / 1,000")
    page.check("#full")
    page.press("#budget", "End")
    expect(b).to_contain_text("0 / 1,000")
    expect(a).to_contain_text("0 / 1,000")
    page.click("#reset")
    page.locator("#plot").click(position={"x": 10, "y": 20})
    assert 0 < float(page.locator("#ms").input_value()) < 10
    page.click("#reset")
    with page.expect_download() as download:
        page.click("#export")
    with Path(download.value.path()).open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 2000
    assert all((int(r["latency_us"]) > 10000) == bool(int(r["over_budget"])) for r in rows)
    assert sum(int(r["over_budget"]) for r in rows) == 456

    def load(recording):
        with page.expect_file_chooser() as chooser:
            page.click("#run0 button")
        chooser.value.set_files({"name": "local.json", "mimeType": "application/json",
                                 "buffer": json.dumps(recording).encode()})

    load({"requests": 3, "concurrency": 1, "payload_bytes": 1024,
          "samples": {"schema": "boundary-latency-v1", "unit": "us", "order": "submission",
                      "values": [10000, 0, 10001]}})
    expect(a).to_contain_text("1 / 3")
    expect(page.locator("#orderStats .orderRow").first).to_contain_text("1 / 3")
    expect(page.locator("#readingLink")).to_be_hidden()
    assert page.locator("#readingLink").get_attribute("href") is None
    page.click("#lane0 button")
    expect(page.locator("#lane0 output")).to_contain_text("#3 · 10.001 ms over")
    expect(page.locator("#warning")).to_contain_text("Payload sizes differ")
    load({"samples": None})
    expect(page.locator("#error")).to_contain_text("unchanged")
    expect(a).to_contain_text("1 / 3")
    page.click("#reset")
    expect(a).to_contain_text("3 / 1,000")
    page.locator("summary").first.click()
    fits()
    page.close()
    print("Portfolio entry points and latency explorer OK", width)


if __name__ == "__main__":
    check_pairs()
    sync_ssm(check=True)
    connector_cases()
    histogram_pair()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"))
        for width in (1366, 768, 390, 320):
            exercise(browser, width)
        browser.close()

"""Replay the two pinned Zuul handlers against the same in-memory Netty fixture."""

import argparse
import csv
import hashlib
import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
HANDLER = "SslHandshakeInfoHandler.java"
TEST = "com.netflix.zuul.netty.server.ssl.HandshakeMatrixTest"


def materialize(line, work, offline):
    digest, url = line.split()
    if url.startswith("https://repo.maven.apache.org/maven2/") and url.endswith(".jar"):
        dest = work / Path(url).name
    elif url.startswith("https://raw.githubusercontent.com/") and url.endswith(
        "/" + HANDLER
    ):
        revision = {"Netflix": "before", "andrsbv": "after"}[url.split("/")[3]]
        dest = work / revision / HANDLER
    else:
        raise ValueError(f"Unexpected artifact in inputs.sha256: {url}")
    if offline:
        data = (offline / digest).read_bytes()
    else:
        with urlopen(url, timeout=90) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch: {url}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as out:
        out.write(data)


def run(work, name, classpath):
    classes = work / name
    output = classes / "actual.csv"
    # Compile only the pinned handler and the test. Resolve surrounding types
    # from the same zuul-core release in both runs.
    subprocess.run(
        [
            "java",
            "--add-modules",
            "ALL-DEFAULT",
            "-m",
            "jdk.compiler/com.sun.tools.javac.Main",
            "-d",
            str(classes),
            "-cp",
            classpath,
            "-processorpath",
            str(work / "lombok-1.18.42.jar"),
            str(classes / HANDLER),
            str(ROOT / "HandshakeMatrixTest.java"),
        ],
        cwd=work,
        check=True,
    )
    subprocess.run(
        [
            "java",
            "-Dorg.slf4j.simpleLogger.defaultLogLevel=error",
            "-cp",
            str(classes) + os.pathsep + classpath,
            "org.junit.platform.console.ConsoleLauncher",
            "execute",
            "--disable-banner",
            "--details=summary",
            "--select-class=" + TEST,
        ],
        cwd=work,
        env={**os.environ, "TLS_CSV": str(output)},
        check=True,
    )
    actual = output.read_text(encoding="ascii")
    expected = (ROOT / f"{name}.csv").read_text(encoding="ascii")
    if actual != expected:
        raise ValueError(f"Unexpected {name} results:\n{actual}")
    rows = list(csv.DictReader(actual.splitlines()))
    total = sum(int(row["events"]) for row in rows)
    print(f"{name}: {total} events for {len(rows)} successful handshakes", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline", type=Path, help="Directory of inputs named by SHA-256"
    )
    args = parser.parse_args()
    manifest = (ROOT / "inputs.sha256").read_text(encoding="ascii").splitlines()
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch).resolve()
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda line: materialize(line, work, args.offline), manifest))
        classpath = os.pathsep.join(str(p) for p in sorted(work.glob("*.jar")))
        for revision in ("before", "after"):
            run(work, revision, classpath)


if __name__ == "__main__":
    main()

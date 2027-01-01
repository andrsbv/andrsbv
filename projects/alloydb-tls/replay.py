"""Run the original and proposed AlloyDB TLS selections on local Java runtimes."""

import argparse
import csv
import os
import re
import subprocess as sp
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
BASE = "d29d9e5ac836aaa744eb14277f56730f76987a02"
PATCH = "9c66edfc7daafbc8c4e2ad1a7977f889143e4f80"
MODULE = "alloydb-jdbc-connector"
SOCKET = f"{MODULE}/src/main/java/com/google/cloud/alloydb/ConnectionSocket.java"
GROUP = "X25519MLKEM768"
MODES = ("AUTO", "JDK", "CONSCRYPT")


def build(repo, temp):
    """Reuse the connector's actual Maven test dependencies for both revisions."""

    def git(*args):
        return sp.check_output(["git", "-C", repo, *args], text=True)

    if git("rev-parse", "HEAD").strip() != PATCH or git("diff", "HEAD", "--name-only"):
        raise ValueError("Build and run from the clean PR commit listed in README.md")
    reports = repo / MODULE / "target/surefire-reports"
    (report,) = reports.glob("TEST-com.google.cloud.alloydb.ConnectionSocketTest*.xml")
    deps = ET.parse(report).find('.//property[@name="java.class.path"]').get("value")
    classes = repo / MODULE / "target/classes"
    if str(classes) not in deps.split(os.pathsep):
        raise ValueError("Rerun Maven in this checkout")
    outputs = {}
    for label, revision in [("before", BASE), ("after", PATCH)]:
        dest = temp / label
        dest.mkdir()
        source = dest / "ConnectionSocket.java"
        source.write_text(git("show", f"{revision}:{SOCKET}"))
        sp.run(
            [
                "javac",
                "--release",
                "8",
                "-proc:none",
                "-Xlint:-options",
                "-cp",
                deps,
                "-d",
                dest,
                source,
                ROOT / "ProviderCheck.java",
            ],
            check=True,
        )
        outputs[label] = os.pathsep.join((str(dest), deps))
    return outputs


def measure(java, classpath, port, cert):
    output = sp.check_output(
        [java, "-cp", classpath, "com.google.cloud.alloydb.ProviderCheck", port, cert],
        text=True,
        timeout=30,
    )
    rows = [line.split(",")[1:] for line in output.splitlines() if line.startswith("ROW,")]
    if [row[1] for row in rows] != list(MODES):
        raise ValueError(f"Incomplete measurements for {java}")
    return rows


def experiment(repo, runtimes, temp):
    builds = build(repo, temp)
    cert, key = temp / "cert.pem", temp / "key.pem"
    sp.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "ec",
            "-pkeyopt",
            "ec_paramgen_curve:prime256v1",
            "-noenc",
            "-keyout",
            key,
            "-out",
            cert,
            "-subj",
            "/CN=localhost",
            "-addext",
            "subjectAltName=DNS:localhost",
            "-days",
            "1",
        ],
        check=True,
    )
    command = [
        "openssl",
        "s_server",
        "-accept",
        "127.0.0.1:0",
        "-cert",
        cert,
        "-key",
        key,
        "-tls1_3",
        "-groups",
        GROUP,
        "-www",
    ]
    data = []
    with sp.Popen(command, stdout=sp.PIPE, stderr=sp.STDOUT, text=True) as peer:
        try:
            for line in peer.stdout:
                ready = re.fullmatch(r"ACCEPT 127\.0\.0\.1:(\d+)", line.strip())
                if ready:
                    break
            else:
                raise RuntimeError("OpenSSL did not start the local TLS peer")
            for java in runtimes:
                old, new = [measure(java, cp, ready[1], cert) for cp in builds.values()]
                for a, b in zip(old, new, strict=True):
                    if a[:2] != b[:2] or a[3] != b[3]:
                        raise ValueError(f"Different runtime, mode or outcome: {a} vs {b}")
                    if a[1] != "AUTO" and a != b:
                        raise ValueError(f"Explicit provider changed: {a} vs {b}")
                    data.append([*a[:3], b[2], a[3], b[3]])
        finally:
            peer.terminate()
            peer.wait(timeout=5)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("connector", type=Path)
    parser.add_argument("java", nargs="+", help="One or more java executables")
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        rows = experiment(args.connector.resolve(), args.java, Path(directory))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "java",
            "mode",
            "before_provider",
            "after_provider",
            "before_handshake",
            "after_handshake",
        ]
    )
    writer.writerows(rows)

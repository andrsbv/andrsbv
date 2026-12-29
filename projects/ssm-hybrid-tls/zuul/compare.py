"""Compile the pinned Zuul components and run the loopback matrix from replay.sh."""
import csv
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
SHARED = ROOT.parents[1] / "security-interop"
FACTORY = "BaseSslContextFactory.java"
HANDLER = "SslHandshakeInfoHandler.java"
PAIR_SHA = "4eb8b5c19e058ff399b3677fe19dff65bc29f65b2cdef5ae44f90660f73b3f32"
FIELDS = "go,factory,handler,binary,build,auth,negotiated,metadata,tag,events,trials"


def download(item, work):
    source, line = item
    digest, url = line.split()
    name = url.split("/")[-1]
    if url.startswith("https://repo.maven.apache.org/maven2/") and name.endswith(".jar"):
        dest = work / name
    elif url.startswith("https://raw.githubusercontent.com/"):
        variant = {
            (SHARED, "Netflix", HANDLER): "original",
            (SHARED, "andrsbv", HANDLER): "optional",
            (ROOT, "andrsbv", HANDLER): "group",
            (ROOT, "Netflix", FACTORY): "zuul",
            (ROOT, "Harini410", FACTORY): "netty",
        }[source, url.split("/")[3], name]
        dest = work / variant / name
    else:
        raise ValueError(url)
    if cache := os.getenv("ZUUL_INPUTS"):
        data = (Path(cache) / digest).read_bytes()
    else:
        with urlopen(url, timeout=90) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch for {url}")
    dest.parent.mkdir(exist_ok=True)
    with dest.open("xb") as stream:
        stream.write(data)


def compile_peers(work):
    items = [(root, line) for root in (SHARED, ROOT)
             for line in (root / "inputs.sha256").read_text(encoding="ascii").splitlines()]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda item: download(item, work), items))

    # Pin the three-way merge as well as each individual input.
    merged = subprocess.check_output(
        ["git", "merge-file", "-p", "group/" + HANDLER, "original/" + HANDLER, "optional/" + HANDLER],
        cwd=work,
    )
    if hashlib.sha256(merged).hexdigest() != PAIR_SHA:
        raise ValueError("Unexpected combined handler")
    (work / "both").mkdir()
    (work / "both" / HANDLER).write_bytes(merged)
    deps = os.pathsep.join(str(p) for p in sorted(work.glob("*.jar")))
    for variant in ("original", "optional", "group", "both", "zuul", "netty"):
        source = HANDLER if variant in ("original", "optional", "group", "both") else FACTORY
        command = ["javac", "-Werror", "-processorpath", "lombok-1.18.42.jar", "-cp", deps,
                   "-d", variant, variant + "/" + source]
        subprocess.run(command, cwd=work, check=True)
    subprocess.run(
        ["javac", "-proc:none", "-Werror", "-cp", os.pathsep.join(("original", "zuul", deps)),
         "-d", "fixture", ROOT / "Loopback.java"], cwd=work, check=True,
    )
    return deps


def verify_clients(root, version):
    for binary in ("sessionmanagerplugin", "ssmcli"):
        for build, setting in (("base", "0"), ("patched", "1")):
            meta = json.loads(subprocess.check_output(["go", "version", "-m", "-json", root / build / binary]))
            defaults = next(s["Value"] for s in meta["Settings"] if s["Key"] == "DefaultGODEBUG")
            if meta["GoVersion"] != version or f"tlsmlkem={setting}" not in defaults.split(","):
                raise ValueError(f"Unexpected Go configuration for {binary} {build}")


def measure(work, clients, version):
    deps = compile_peers(work)
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256",
         "-noenc", "-days", "1", "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
         "-keyout", "local.key", "-out", "local.pem"],
        cwd=work, check=True, stderr=subprocess.DEVNULL,
    )
    output = StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(FIELDS.split(","))
    for factory in ("zuul", "netty"):
        for handler in ("original", "group", "optional", "both"):
            # Each JVM sees just one pair of source-built classes ahead of zuul-core.
            cp = os.pathsep.join((handler, factory, "fixture", deps))
            run = subprocess.check_output(
                ["java", "-XX:-UsePerfData", "-Dorg.slf4j.simpleLogger.defaultLogLevel=off",
                 "-cp", cp, "Loopback", clients],
                text=True, cwd=work, timeout=150,
            )
            rows = list(csv.reader(run.splitlines()))
            if len(rows) != 8 or any(len(row) != 8 for row in rows):
                raise ValueError(f"Incomplete results for {factory} {handler}")
            for row in rows:
                writer.writerow([version, factory, handler, *row])
    return output.getvalue()


def main():
    version, = sys.argv[1:]
    clients = Path.cwd()
    verify_clients(clients, version)
    with tempfile.TemporaryDirectory() as scratch:
        output = measure(Path(scratch).resolve(), clients, version)
    sys.stdout.write(output)
    reference = ROOT / f"{version}.csv"
    if reference.exists():
        if output.encode("ascii") != reference.read_bytes():
            raise SystemExit(f"Results differ from {reference.name}")
        print(f"Matched {reference.name}", file=sys.stderr)


if __name__ == "__main__":
    main()

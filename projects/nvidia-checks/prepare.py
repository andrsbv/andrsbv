"""Fetch pinned inputs into a new directory. Run the measurements separately."""

import argparse
import shutil
from hashlib import sha256
from importlib.metadata import distribution
from pathlib import Path
from urllib.request import urlopen

from tls_options import BASE, HASHES, HEADS

REVISION = "4a256b917b8fdcc14f34d96de84255262b0e4781"
SOURCES = {
    "nvflare/app_common/statistics/numeric_stats.py": "cd410fd90a35ed4ceba11591a2d2edf16000c7bacbbeacb4b95f3a9d97428666",
    "nvflare/app_common/statistics/numpy_utils.py": "fd35650aed37d787e02317584a2125fc3c892ded248fae8b61376682759abed7",
    "nvflare/app_common/statistics/statistics_config_utils.py": "e70b1565b9a84f2cd0c48c4469f905c01d48225c2c85b55a8d8496d3d5149c0b",
    "nvflare/app_common/abstract/statistics_spec.py": "73664621bbaa9ba4ced17362341e54981a579487cce2fdfe3628bbb351075fe2",
    "nvflare/app_opt/statistics/visualization/statistics_visualization.py": "6b614d0a1ffbec3f82ec5b92006871dbfa54181782504e5954dcc766064c7762",
    "nvflare/app_common/app_constant.py": "3d35850a3b6379872270a722ad184f90c5f9ef635be1041721f1be86f0351209",
}


def fetch(repository, revision, path, expected):
    url = f"https://raw.githubusercontent.com/{repository}/{revision}/{path}"
    # Only the fixed repositories, revisions and paths in this module and tls_options.
    with urlopen(url, timeout=30) as response:
        data = response.read()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"source mismatch for {url}")
    return data


def prepare(kind, target):
    target.mkdir()
    if kind == "tls":
        for (connector, version), digest in HASHES.items():
            path = f"auto_ontology/connectors/{connector}.py"
            revision = BASE if version == "base" else HEADS[connector]
            repository = "NVIDIA/auto-ontology" if version == "base" else "ksaiharshavinay/auto-ontology"
            data = fetch(repository, revision, path, digest)
            dest = target / version / path
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(data)
        return

    package = distribution("nvflare")
    if package.version != "2.9.2":
        raise ValueError("Use the NVFlare 2.9.2 wheel for the remaining imports")
    shutil.copytree(
        package.locate_file("nvflare"), target / "nvflare", ignore=shutil.ignore_patterns("__pycache__")
    )
    for path, digest in SOURCES.items():
        data = fetch("NVIDIA/NVFlare", REVISION, path, digest)
        (target / path).write_bytes(data)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("kind", choices=("tls", "nvflare"))
    cli.add_argument("target", type=Path)
    args = cli.parse_args()
    prepare(args.kind, args.target)

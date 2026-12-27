"""Fetch pinned inputs into a new directory. Run the measurements separately."""

import argparse
import shutil
from hashlib import sha256
from importlib.metadata import distribution
from pathlib import Path
from urllib.request import urlopen

from tls_options import BASE, HASHES, HEADS

REVISION = "4a256b917b8fdcc14f34d96de84255262b0e4781"
PR_BASE = "4dbb72f9e97589a2870b662a725bcb122179b86b"
PR_HEAD = "8613d07bcf8edd56631826cb3218e3b609a043e6"
VISUALIZATION = "nvflare/app_opt/statistics/visualization/statistics_visualization.py"
TEST = "tests/unit_test/app_opt/statistics/visualization/statistics_visualization_test.py"
SOURCES = {
    "nvflare/app_common/statistics/numeric_stats.py": "cd410fd90a35ed4ceba11591a2d2edf16000c7bacbbeacb4b95f3a9d97428666",
    "nvflare/app_common/statistics/numpy_utils.py": "fd35650aed37d787e02317584a2125fc3c892ded248fae8b61376682759abed7",
    "nvflare/app_common/statistics/statistics_config_utils.py": "e70b1565b9a84f2cd0c48c4469f905c01d48225c2c85b55a8d8496d3d5149c0b",
    "nvflare/app_common/abstract/statistics_spec.py": "73664621bbaa9ba4ced17362341e54981a579487cce2fdfe3628bbb351075fe2",
    VISUALIZATION: "6b614d0a1ffbec3f82ec5b92006871dbfa54181782504e5954dcc766064c7762",
    "nvflare/app_common/app_constant.py": "3d35850a3b6379872270a722ad184f90c5f9ef635be1041721f1be86f0351209",
}
# The base moved after the initial report. Keep both snapshots reproducible.
BASE_SOURCES = {
    **SOURCES,
    "nvflare/app_common/statistics/numeric_stats.py": "0ec52bf98df7f5002e46f24724b26a66deed7f0fb2e9113f2c44e253db900929",
}
HEAD_SOURCES = {
    **BASE_SOURCES,
    VISUALIZATION: "dcbb9c6819742ea023f9ab19d6c359f048bae3cc981f66810e743c23b226380d",
    TEST: "c9c83b92cfe8e2ce6a24ab366edef84208e6981292b5add4a36b99483d164229",
}
SNAPSHOTS = {
    "nvflare": ("NVIDIA/NVFlare", REVISION, SOURCES),
    "6135-base": ("NVIDIA/NVFlare", PR_BASE, BASE_SOURCES),
    "6135-head": ("Eruditi/NVFlare", PR_HEAD, HEAD_SOURCES),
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
    repository, revision, sources = SNAPSHOTS[kind]
    for path, digest in sources.items():
        data = fetch(repository, revision, path, digest)
        dest = target / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("kind", choices=("tls", *SNAPSHOTS))
    cli.add_argument("target", type=Path)
    args = cli.parse_args()
    prepare(args.kind, args.target)

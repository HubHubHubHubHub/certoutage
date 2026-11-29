"""Check the published wheel/sdist data set, integrity and wheel size budget."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import tarfile
import zipfile

LARGE_BANKS = frozenset(("m1_N8.npz", "m1_N64.npz", "m2_N8.npz", "m3_N8.npz", "commun.npz"))
MAX_WHEEL_BYTES = 6_000_000


def check(path: Path) -> dict:
    if path.suffix == ".whl":
        if path.stat().st_size > MAX_WHEEL_BYTES:
            raise ValueError("Wheel exceeds the 6 MB budget")
        with zipfile.ZipFile(path) as archive:
            entries = {name: archive.read(name) for name in archive.namelist() if not name.endswith("/")}
        prefix = "certoutage/data/"
    else:
        with tarfile.open(path, "r:gz") as archive:
            entries = {member.name: archive.extractfile(member).read()
                       for member in archive.getmembers() if member.isfile()}
        roots = {name.split("/", 1)[0] for name in entries}
        if len(roots) != 1:
            raise ValueError("The sdist must have exactly one root")
        root = roots.pop() + "/"
        prefix = root + "src/certoutage/data/"
        for required in ("tests/conftest.py", "tests/regression/fixtures/table_ii.json", "docs/API.md",
                         "docs/GUARANTEES.md", "README.md", "CONTRIBUTING.md"):
            if root + required not in entries:
                raise ValueError(f"The sdist is missing {required}")
    present = {name[len(prefix):] for name in entries if name.startswith(prefix)}
    if present & LARGE_BANKS:
        raise ValueError("Distribution contains a large bank: " + ", ".join(sorted(present & LARGE_BANKS)))
    manifest = json.loads(entries[prefix + "MANIFEST.json"])
    expected = (manifest.keys() - LARGE_BANKS) | {"MANIFEST.json", "BANK_SET.json"}
    if present != expected:
        raise ValueError(f"Unexpected data files: missing={sorted(expected-present)}, extra={sorted(present-expected)}")
    for name in manifest.keys() - LARGE_BANKS:
        content, pin = entries[prefix + name], manifest[name]
        if len(content) != pin["bytes"] or sha256(content).hexdigest() != pin["sha256"]:
            raise ValueError(f"Distribution data integrity failure: {name}")
    result = dict(file=path.name, bytes=path.stat().st_size, data=sorted(present))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path, nargs="+", help="wheel/sdist files or directories containing them")
    args = parser.parse_args()
    paths = [item for path in args.paths for item in
             (sorted(path.glob("*.whl")) + sorted(path.glob("*.tar.gz")) if path.is_dir() else [path])]
    if not paths:
        parser.error("no distributions found")
    for path in paths:
        print(json.dumps(check(path)), flush=True)


if __name__ == "__main__":
    main()

"""The installed package and built artifacts retain only the small pinned banks."""
from importlib.resources import files
import importlib.util
from pathlib import Path
import zipfile

import pytest

from certoutage import _banks

ROOT = Path(__file__).resolve().parents[2]
LARGE = {"m1_N8.npz", "m1_N64.npz", "m2_N8.npz", "m3_N8.npz", "commun.npz"}


def _checker():
    spec = importlib.util.spec_from_file_location("check_distribution", ROOT / "tools/check_distribution.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _wheel(path, extra=None):
    with zipfile.ZipFile(path, "w") as archive:
        for resource in files("certoutage").joinpath("data").iterdir():
            if resource.is_file():
                archive.writestr("certoutage/data/" + resource.name, resource.read_bytes())
        if extra:
            archive.writestr(*extra)
    return path


def test_installed_and_source_data_exclude_large_banks():
    expected = (_banks.manifest().keys() - LARGE) | {"MANIFEST.json", "BANK_SET.json"}
    installed = {p.name for p in files("certoutage").joinpath("data").iterdir() if p.is_file()}
    source = {p.name for p in (ROOT / "src/certoutage/data").iterdir() if p.is_file()}
    assert installed == source == expected
    assert not installed & LARGE


def test_wheel_budget_is_six_megabytes(tmp_path):
    path = _wheel(tmp_path / "large.whl", ("padding", b"x" * 6_000_001))
    with pytest.raises(ValueError, match="6 MB"):
        _checker().check(path)


def test_distribution_rejects_reintroduced_bank(tmp_path):
    path = _wheel(tmp_path / "reintroduced.whl", ("certoutage/data/commun.npz", b"unexpected"))
    with pytest.raises(ValueError, match="large bank.*commun.npz"):
        _checker().check(path)


def test_distribution_rejects_missing_small_bank(tmp_path):
    path = tmp_path / "missing.whl"
    with zipfile.ZipFile(path, "w") as archive:
        for resource in files("certoutage").joinpath("data").iterdir():
            if resource.is_file() and resource.name != "SIG_24.npz":
                archive.writestr("certoutage/data/" + resource.name, resource.read_bytes())
    with pytest.raises(ValueError, match="missing=.*SIG_24.npz"):
        _checker().check(path)

"""Black-box checks of the wheel-only and required-bank test configurations."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from certoutage import _banks

ROOT = Path(__file__).resolve().parents[2]


def _session(tmp_path, *, source=None, require=False, body=None):
    shutil.copyfile(ROOT / "tests/conftest.py", tmp_path / "conftest.py")
    (tmp_path / "pytest.ini").write_text("[pytest]\nmarkers = remote_banks: needs the five large banks\n", encoding="utf-8")
    (tmp_path / "test_probe.py").write_text(body or (
        "import pytest\n"
        "def test_local(): pass\n"
        "@pytest.mark.remote_banks\n"
        "def test_remote(): pass\n"), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("CERTOUTAGE_")}
    env.update(CERTOUTAGE_CACHE_DIR=str(tmp_path / "empty"), CERTOUTAGE_OFFLINE="1")
    if source is not None:
        env["CERTOUTAGE_TEST_BANKS"] = str(source)
    if require:
        env["CERTOUTAGE_REQUIRE_BANKS"] = "1"
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-ra", str(tmp_path)],
                          cwd=tmp_path, env=env, capture_output=True, text=True, timeout=30)


def test_missing_banks_skip_only_marked_tests(tmp_path):
    result = _session(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "1 passed, 1 skipped" in result.stdout
    assert "run certoutage.fetch_banks(8, 64)" in result.stdout


def test_required_bank_run_refuses_missing_source(tmp_path):
    result = _session(tmp_path, require=True)
    assert result.returncode != 0
    assert "CERTOUTAGE_REQUIRE_BANKS=1" in result.stderr
    assert "the five large banks are not installed" in result.stderr
    assert "skipped" not in result.stdout


def test_corrupt_test_source_is_an_integrity_error(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "commun.npz").write_bytes(b"corrupt")
    result = _session(tmp_path, source=source)
    assert result.returncode != 0
    assert "Test bank integrity failure" in result.stderr
    assert "commun.npz" in result.stderr
    assert "skipped" not in result.stdout


@pytest.fixture
def isolated_store(monkeypatch, tmp_path):
    monkeypatch.setenv("CERTOUTAGE_CACHE_DIR", str(tmp_path / "redirected"))


@pytest.mark.remote_banks
@pytest.mark.usefixtures("isolated_store")
def test_redirected_cache_receives_verified_banks():
    for name in ("m1_N8.npz", "m1_N64.npz", "m2_N8.npz", "m3_N8.npz", "commun.npz"):
        content, origin = _banks._resolve(name)
        assert origin == "fetched"
        assert (_banks.cache_dir() / "fetched" / name).read_bytes() == content
        assert len(content) == _banks.manifest()[name]["bytes"]


@pytest.mark.remote_banks(copy=False)
def test_required_bank_run_rejects_explicit_skip(tmp_path, reference_bank_cache):
    result = _session(tmp_path, source=reference_bank_cache / "fetched", require=True,
                      body="import pytest\n@pytest.mark.remote_banks\n"
                           "@pytest.mark.skip(reason='unexpected skip')\n"
                           "def test_remote(): pass\n")
    assert result.returncode != 0
    assert "forbids skipping a remote_banks test" in result.stdout

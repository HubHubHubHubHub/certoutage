"""Verified test-bank sources and explicit offline/full-suite configurations."""
from hashlib import sha256
from importlib.resources import files
import ipaddress
import os
from pathlib import Path
import sys

import pytest

from certoutage import _banks

LARGE_BANKS = ("m1_N8.npz", "m1_N64.npz", "m2_N8.npz", "m3_N8.npz", "commun.npz")
MISSING_BANKS = "the five large banks are not installed; run certoutage.fetch_banks(8, 64)"


def _verified(content, name):
    pin = _banks.manifest()[name]
    if len(content) != pin["bytes"] or sha256(content).hexdigest() != pin["sha256"]:
        raise pytest.UsageError(f"Test bank integrity failure (SHA-256 or byte count): {name}")
    return content


def _bank_sources():
    # Capture the launch cache before any test fixture redirects it.
    explicit = os.environ.get("CERTOUTAGE_TEST_BANKS")
    directory = Path(explicit) if explicit else _banks.cache_dir() / "fetched"
    package = files("certoutage").joinpath("data")
    result = {}
    for name in LARGE_BANKS:
        # An explicit test source must be verified even if a package copy exists.
        candidate = directory / name if explicit else package.joinpath(name)
        if not explicit and not candidate.is_file():
            candidate = directory / name
        try:
            content = candidate.read_bytes()
        except FileNotFoundError:
            continue
        except OSError as error:
            raise pytest.UsageError(f"Test bank integrity failure: {name}: {error}") from error
        result[name] = _verified(content, name)
    return result


def _offline_network_guard(event, args):
    if event == "socket.connect":
        address = args[1]
        if isinstance(address, tuple):
            host = address[0]
            try:
                local = ipaddress.ip_address(host).is_loopback
            except ValueError:
                local = host == "localhost"
            if not local:
                raise RuntimeError(f"Offline test suite refused a non-loopback connection: {host}")


def pytest_configure(config):
    config._large_bank_bytes = _bank_sources()
    config._require_banks = os.environ.get("CERTOUTAGE_REQUIRE_BANKS") == "1"
    if config._require_banks and len(config._large_bank_bytes) != len(LARGE_BANKS):
        raise pytest.UsageError("CERTOUTAGE_REQUIRE_BANKS=1: " + MISSING_BANKS)
    if os.environ.get("CERTOUTAGE_OFFLINE", "0") not in ("", "0"):
        sys.addaudithook(_offline_network_guard)


def pytest_collection_modifyitems(config, items):
    if len(config._large_bank_bytes) != len(LARGE_BANKS):
        for item in items:
            if item.get_closest_marker("remote_banks"):
                item.add_marker(pytest.mark.skip(reason=MISSING_BANKS))


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if (item.config._require_banks and item.get_closest_marker("remote_banks")
            and report.skipped):
        report.outcome = "failed"
        report.longrepr = (str(item.path), item.location[1],
                           "CERTOUTAGE_REQUIRE_BANKS=1 forbids skipping a remote_banks test: " + item.nodeid)


def _copy_banks(config, directory):
    if len(config._large_bank_bytes) != len(LARGE_BANKS):
        raise _banks.BankNotAvailable(MISSING_BANKS)
    directory.mkdir(parents=True, exist_ok=True)
    for name, content in config._large_bank_bytes.items():
        destination = directory / name
        if destination.exists():
            _verified(destination.read_bytes(), name)
        else:
            # Independent copies: a tampering test cannot damage its source.
            destination.write_bytes(content)


@pytest.fixture(scope="session")
def reference_bank_cache(request, tmp_path_factory):
    """A separate verified source for fixtures that read the historical arrays."""
    cache = tmp_path_factory.mktemp("reference_banks")
    _copy_banks(request.config, cache / "fetched")
    return cache


@pytest.fixture(autouse=True)
def install_remote_banks(request):
    marker = request.node.get_closest_marker("remote_banks")
    if (marker is None or not marker.kwargs.get("copy", True)
            or len(request.config._large_bank_bytes) != len(LARGE_BANKS)):
        return
    # Explicit dependency on the existing redirection, before placing any file.
    if "isolated_store" in request.fixturenames:
        request.getfixturevalue("isolated_store")
    _copy_banks(request.config, _banks.cache_dir() / "fetched")

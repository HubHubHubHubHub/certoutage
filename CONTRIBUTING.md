# Contributing to certoutage

Thank you for your interest. certoutage is maintained by one person; reports,
questions and proposals are all welcome, and every one is read. This page
says how to report a problem, how to propose a change, how to run the tests,
and the one rule every change must keep: **no guarantee weakens silently**.

## Reporting a problem or asking for a feature

Use the issue tracker and its forms (bug report, feature request,
question): <https://github.com/HubHubHubHubHub/certoutage/issues/new/choose>.
[SUPPORT.md](SUPPORT.md) says what to include and what to expect.

The most valuable report is a **certified result that is wrong**: an
enclosure that does not contain the true value, or a decision (`feasible`,
`excluded`) that does not hold. Please report it even if you are not sure;
give the version (`certoutage.__version__`), the Python version, the
operating system and the shortest code that shows it.

## Proposing a change

1. For anything beyond a typo, open an issue first and describe the change.
   The supported model is deliberately limited (*Scope* in the README):
   extending it means extending what is certified, and that needs a
   discussion of the mathematics before the code.
2. Then open a pull request against `main`. Keep it focused on one change,
   and say in its description what changes for a user.
3. Add a line under `## Unreleased` in [CHANGELOG.md](CHANGELOG.md).
4. Code, comments, messages and documentation are in English. A message
   about one argument starts with its name (`target must lie in ...`);
   other messages start with a capital letter.
5. A change to the public API follows [docs/STABILITY.md](docs/STABILITY.md)
   (what is public, exceptions, versions, deprecation).
   `tests/unit/test_public_api.py` records the API; update it, STABILITY.md
   and the changelog in the same change.
6. Contributions are accepted under the license of the file they change:
   BSD-3-Clause for new code ([LICENSE](LICENSE)); see
   [LICENSES.md](LICENSES.md) for extracted code and data.

## Running the tests

Python 3.10 or later is required. From a clone of the repository:

```sh
python -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
.venv/bin/python -m pytest
```

On Windows, use `.venv\Scripts\python`. This first run skips tests marked
`remote_banks` when the five large banks are absent. To run the complete
bank-dependent suite, fetch once and require their presence:

```sh
.venv/bin/python tools/fetch_test_banks.py
CERTOUTAGE_REQUIRE_BANKS=1 CERTOUTAGE_SLOW_TESTS=1 .venv/bin/python -m pytest
```

The fetch script calls `certoutage.fetch_banks(8, 64)`. Set
`CERTOUTAGE_BANKS_DIRECTORY=/path/to/deposit` to install offline. Alternatively,
set `CERTOUTAGE_TEST_BANKS=/path/to/five-files`; no download is then needed.
The conftest otherwise reads `fetched/` in the launch cache, before fixtures
redirect `CERTOUTAGE_CACHE_DIR`. It verifies every file's size and SHA-256
before use and copies verified files into redirected caches. A corrupt
source is an error. `CERTOUTAGE_REQUIRE_BANKS=1` fails if a bank is missing
or any marked test tries to skip; `CERTOUTAGE_SLOW_TESTS=1` enables the
marked forced-generation control. The separate local-deposit and published
mirror opt-in controls retain their own switches below.

Every environment variable the package, the test suite or the fetch script
reads, in one place. None is needed for an ordinary `pytest` run.

| Variable | Read by | Effect |
|---|---|---|
| `CERTOUTAGE_CACHE_DIR` | package | Directory of the bank store (fetched and generated banks); the tests redirect it to a temporary directory. |
| `CERTOUTAGE_OFFLINE` | package, tests | Any non-empty value other than `0` forbids downloads (`fetch_banks(..., directory=...)` still works); the test guard then also refuses non-loopback sockets. |
| `CERTOUTAGE_BANKS_URL` | package | One location (HTTPS URL or `{file}` template) that `fetch_banks` uses instead of the registered mirrors when no `url=` is given. |
| `CERTOUTAGE_TEST_BANKS` | tests | Directory holding the five large banks; verified, then copied into each test cache. No download. |
| `CERTOUTAGE_REQUIRE_BANKS` | tests | `1`: fail if a large bank is missing or a `remote_banks` test would skip. |
| `CERTOUTAGE_SLOW_TESTS` | tests | `1`: run the forced real-generation control in `test_prepare.py`. |
| `CERTOUTAGE_BANKSET_DIR` | tests | Path to a local copy of the published bank deposit; enables the real-deposit control in `test_fetch.py`. |
| `CERTOUTAGE_REAL_MIRRORS` | tests | `1`: enables the control of the published mirrors (network). |
| `CERTOUTAGE_BANKS_DIRECTORY` | `tools/fetch_test_banks.py` | Install the five banks from this local deposit instead of downloading them. |

Use `remote_banks` only for cases that actually need one of the five files,
including dependencies of reference fixtures. Mark individual parameter
cases when only those cases need banks. The marker's `copy=False` option
keeps a test cache empty when its separately verified reference fixture
supplies arrays, or when the test exercises explicit retrieval itself.
Tests asserting the absence of `fetched/` must retain that assertion.
**Never recommit the five files to `src/certoutage/data/`.** They are ignored
and explicitly excluded from both distributions; their manifest pins stay.

Continuous integration builds and installs a wheel, checks its 6 MB budget
and data inventory, and runs the full bank-dependent suite on Ubuntu
(Python 3.10 to 3.14), macOS and Windows (Python 3.11 and 3.14), plus
`python -O` on Ubuntu 3.13. Banks are restored from an Actions cache keyed
by OS and both manifests, and fetched only on a cache miss. A separate
Ubuntu 3.13 job starts with an empty bank cache and `CERTOUTAGE_OFFLINE=1`:
all unmarked tests run, including Table II and the PPP regressions. The
offline test guard also refuses non-loopback socket connections. A pull
request must pass all of these jobs.

The suite includes regression tests that reproduce the archived results
**bit for bit**: floats are compared through `float.hex`, not with a
tolerance. `tests/regression/test_table_ii_example.py` runs
`examples/table_ii.py --json` and compares its output with a stored fixture.

## The fail-closed rule

certoutage returns bounds that are certified for a stated model. A change
may make a result less precise; it must never make a result less true, and
it must never do either without saying so. In practice:

- **Certifying files** are `src/certoutage/api.py`, `models.py`,
  `_runtime.py`, `_generate.py`, `_generate_gain.py`, `_nakagami.py`, `_chernoff.py`,
  `_banks.py`, `_prepare.py`, `_fetch.py` and `_vendor/`. `models.py`
  holds the validation of the inputs, the check that every result is a
  valid probability interval, and the outward display. A change to the
  logic of any of them is declared in
  [docs/LOGIC_CHANGES.md](docs/LOGIC_CHANGES.md): what changes, what is
  preserved, and how this was checked. For an extracted file, the digest
  recorded in [docs/EXTRACTION.json](docs/EXTRACTION.json)
  (`post_release_sha256`) and its description are updated in the same
  change; a test checks the digests.
- **Outputs are compared before and after.** For such a change, compare the
  outputs of all regression tests before and after (through `float.hex`).
  An interval that becomes **wider** is acceptable if it is declared. An
  interval that becomes **narrower** needs a new argument (a proof or a
  sharper certified bound), stated in the pull request; numerical agreement
  alone is not one.
- **Every promise has a test.** [docs/GUARANTEES.md](docs/GUARANTEES.md)
  lists each promise the package makes, the file that keeps it and the tests
  that check it; `tests/unit/test_guarantees.py` fails if a row cites a
  missing test. A new promise in the README, the API or the contract gets a
  row and a test in the same change. A promise that cannot be tested yet is
  listed in the last section of that file, not left implicit.
- **Errors stay errors.** An unsupported input raises an exception; it is
  never answered `inconclusive` and never rounded to a supported case. A
  failed integrity check raises `IntegrityError`; it never becomes a result.
  Guards must hold under `python -O`: use explicit checks that raise, not
  `assert`.
- **Data.** A new bundled bank is listed in `data/MANIFEST.json` with
  its SHA-256 digest, and its license is stated in [LICENSES.md](LICENSES.md).
  The reference digest of the manifest is pinned in `_banks.py`. Queries
  never write banks and never access the network.

## Generated-bank compatibility

`_prepare.py` owns explicit preparation, dependency plans, canonical identity,
one-core cost estimates and the private forced-reproduction audit hook.
`_banks.py` verifies schema-1 descriptors, file digests, sizes and production
array structure; public queries never invoke its writer implicitly.
Local generated banks have descriptors in `<cache>/generated/`, and never
change the bundled manifest.

`GENERATION_VERSION` in `_generate_gain.py` is part of every generated name.
`test_certifying_source_digest_is_pinned` pins `_prepare._code_sha256()`:
SHA-256 of each filename in `_SOURCE_FILES` (UTF-8), NUL, its exact source
bytes, then NUL, in the declared order. Reads check it too: a bank from a
certifying generator is accepted only if its recorded digest is listed for
its generator version in `_banks._ACCEPTED_CODE`. Any change to these sources
therefore requires a decision. Either the change is numerically neutral,
proved by a byte-for-byte regression of the generated banks: add the new
digest to the current version's set and update the pin. Or stored arrays or
their interpretation can change: increment GENERATION_VERSION and give it its
own set. Never remove or edit an existing digest: the published bank set
carries version "1" and its digest. The initial integration uses version
"1": added identity adapters and scope metadata leave every certifying
kernel unchanged.

The default preparation tests replace full generators with structurally
valid trivial bounds. Real forced generation is opt-in:
`CERTOUTAGE_SLOW_TESTS=1 python -m pytest tests/unit/test_prepare.py`.
Set `CERTOUTAGE_CACHE_DIR` for an isolated store when running examples.

## Published-bank compatibility

`_fetch.py` owns explicit verified retrieval, safe archive validation,
nonreplacement of existing banks and the all-combinations readiness check.
Changing the published set requires copying its exact manifest bytes to
`data/BANK_SET.json` and updating `BANK_SET_SHA256` together. Never obtain
trust pins from a remote manifest. The five large external banks use
`data/MANIFEST.json` pins, which must agree with the set's embedded entries.
The registered mirrors are the published Zenodo record and GitHub release;
the pinned files are identical on both.

`tests/unit/test_fetch.py` uses small synthetic banks and local HTTP servers;
it never needs a remote host. Its reference fixtures do need the five pinned
large files. Real-deposit tests are opt-in with
`CERTOUTAGE_BANKSET_DIR=/path/to/deposit`. Published-mirror controls are
opt-in with `CERTOUTAGE_REAL_MIRRORS=1`. The private
`_banks._withhold_embedded` context manager simulates absent package files;
it is only an audit hook. Queries and dry runs must never fetch implicitly.

## Dependency policy

Every certified bound is computed by Arb, through python-flint, so the
version of python-flint is part of what a result means:

- **python-flint is pinned exactly** (`python-flint==0.9.0` in
  `pyproject.toml`, and the same in `codemeta.json`). It moves to a new
  version only in a release, after every regression has been run again with
  that version and found bit for bit identical, or after each difference has
  been declared in [docs/LOGIC_CHANGES.md](docs/LOGIC_CHANGES.md) under the
  fail-closed rule above. That release changes the pin and the stored
  fixtures together.
- **The contract names the python-flint actually imported.** The field
  `Contract.interval_library` is read from `flint.__version__` when the
  result is built, not copied from the pin. If python-flint has been
  replaced by hand, the result says so, and
  `test_declared_dependency_matches_the_imported_engine` fails; the
  regression tests fail only if a bit of their output changes. The field
  names the Python binding, not the FLINT C library it was built against:
  the pinned wheels fix both, a build from source may not.
- **NumPy** only carries arrays between Arb computations and is allowed a
  range (`numpy>=2.0,<3`). Continuous integration runs the suite with the
  newest NumPy in that range on every push.
- **Optional dependencies** (the `test` and `regenerate` extras) are given
  lower bounds or ranges; the package itself imports none of them.

`tests/unit/test_release.py` checks that the pin, `codemeta.json` and the
imported engine agree.

If you are unsure whether a change weakens a guarantee, say so in the pull
request: the question is welcome, and it will be answered before merging.

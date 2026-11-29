# Stability, versions and deprecation

This page says what the public API of certoutage is, which exceptions it
raises, and what a version number promises. The rules on versions apply
from release 1.0.0; until then they are the target, and every 0.x release
already lists in the [changelog](../CHANGELOG.md) anything that could break
existing code. `tests/unit/test_public_api.py` records the shape of the
public API; a change to it fails that test until the record, this page and
the changelog are updated together.

## The public API

The public API is **exactly the names in `certoutage.__all__`, imported from
`certoutage` itself**:

| Group | Names |
|---|---|
| Inputs | `Model` (with `Model.from_link`), `Numerics`, `SNRGrid` |
| Queries | `outage_enclosure`, `floor`, `required_snr`, `compare_approximations`, `largest_interferer_bound`, `threshold_difference`, `clear_cache` |
| Results | `Enclosure` (with `as_dict`, `format`), `SNRDecision` (with the `contract` property), `ComparisonRow`, `ThresholdDifference` (with `format`), `Contract` |
| Banks | `prepare`, `fetch_banks`, `PreparedBank` |
| Exceptions | `CertoutageError`, `IntegrityError`, `BankNotAvailable`, `BankDownloadError` |

For each of these, the public part is:

- the parameter names of functions and methods, the order of the
  parameters that can be passed by position, and the default values;
- the names and order of the dataclass fields (all public dataclasses are
  frozen), and the documented meaning of each field;
- the machine-readable values: `convention` (`C-TX`, `C-INR`), `gain`
  (`exact`, `eq3`, `chernoff`), `interference` (`PPP`, `Gamma`, `mean`,
  `none`), `bank_policy` (`auto`, `fresh`), `SNRDecision.status`
  (`feasible`, `excluded`, `inconclusive`), `ComparisonRow.diagnostic`
  (`falsely feasible`, `masked`), `Contract.source` and `PreparedBank.origin`;
- the documented behaviour in [API.md](API.md) and [CONTRACT.md](CONTRACT.md),
  including the order of the six rows of `compare_approximations` and the
  `[lower, upper]` form of the `format` methods;
- `certoutage.__version__`;
- the environment variables `CERTOUTAGE_CACHE_DIR`, `CERTOUTAGE_OFFLINE` and
  `CERTOUTAGE_BANKS_URL`, and the use of `XDG_CACHE_HOME`;
- the bank store on disk: `<cache>/generated/` and `<cache>/fetched/`, with
  schema-1 descriptors (see *Banks and caches* below).

Not public, and free to change in any release:

- the modules `certoutage.api` and `certoutage.models`, which hold the
  implementation: import from `certoutage`, not from them. Their other
  names (`DEFAULT_NUMERICS`, `DEFAULT_GRID`, `SIZES`, `N_RANGE`, `decimal`,
  and the type aliases `Scalar`, `Gain`, `Interference`, `Status`) are
  internal;
- every module or name that starts with an underscore, for instance
  `certoutage._fetch.MIRRORS` (the default bank locations, which
  [API.md](API.md) lists for information; choose a location with `url=` or
  `CERTOUTAGE_BANKS_URL`) and the audit hooks;
- the scripts in `tools/` and the environment variables used only by the
  tests ([CONTRIBUTING.md](../CONTRIBUTING.md));
- **text meant for people**: exception and warning messages,
  `Contract.quantity`, `Contract.assumptions`, `Contract.notes`,
  `SNRDecision.reason`, `SNRDecision.scope` and `ComparisonRow.label`. Do not
  parse them; use the machine-readable fields above.

## Exceptions

```
Exception
└── CertoutageError
    ├── IntegrityError          (also a RuntimeError)
    └── BankNotAvailable        (also a LookupError)
        └── BankDownloadError
```

- `IntegrityError`: a bank, a manifest, a descriptor or a downloaded file
  failed verification. No result is produced from it.
- `BankNotAvailable`: a bank that a query or a preparation needs is absent;
  the message names the call that provides it (`fetch_banks(N)` or
  `prepare(...)`).
- `BankDownloadError`: an explicit retrieval failed before verified content
  was available (offline mode, network, TLS, redirects, missing `lzma`).

Invalid arguments raise built-in exceptions:

- `ValueError` for an argument whose value is invalid: outside the
  documented scope, an option that is not listed, a number given as a
  boolean, a float where an exact integer is required, an unreadable number,
  or a combination that is not covered (for instance Chernoff with m = 2).
- `TypeError` for an argument that must be a certoutage object (`Model`,
  `Numerics`, `SNRGrid`, `SNRDecision`) or a boolean flag (`dry_run`,
  `fetch`) and is not, and for a keyword argument that is not accepted
  (as Python does, and for `d1` / `d2` in `Model.from_link`).

`ArithmeticError` means that an internal certification check failed, or
that an `Enclosure` built by hand is not a probability interval. The
package returns no result in that case (fail-closed). It is not expected in
normal use: please report it. `fetch_banks` issues a `RuntimeWarning` when
it preserves an existing valid bank whose bytes differ from the published
set.

To catch everything the package raises on purpose:

```python
from certoutage import CertoutageError, outage_enclosure

try:
    result = outage_enclosure(model, 1, 20)
except CertoutageError as error:   # bank absent, corrupt or not downloaded
    ...
except (ValueError, TypeError) as error:   # invalid input
    ...
```

From 1.0.0 the exception class raised for a documented refusal changes only
in a major release, except to a subclass of the earlier one.

## Versions

Versions follow [Semantic Versioning](https://semver.org/) from 1.0.0. Because
the results are certificates, the rules also cover numbers, banks and
dependencies.

**Major** (2.0.0): removing or renaming a public name, parameter or field;
changing a default; reordering positional parameters or dataclass fields;
changing the meaning of an option, a field or a result; changing the
exception class of a documented refusal (other than to a subclass); no
longer reading a bank store written by an earlier 1.x release.

**Minor** (1.1.0):

- additions: names, keyword-only parameters whose default keeps the earlier
  behaviour, dataclass fields appended at the end with a default, option
  values, a wider accepted scope;
- deprecations (below);
- numerical changes: an enclosure may become wider, declared in
  [LOGIC_CHANGES.md](LOGIC_CHANGES.md); it may become narrower only with a
  new argument (a proof or a sharper certified bound), never on numerical
  agreement alone;
- a new python-flint pin, under the [dependency
  policy](../CONTRIBUTING.md#dependency-policy);
- a new generator version for prepared banks: banks prepared by an earlier
  version are then refused with `IntegrityError` and its remedy (prepare
  again), never read with another meaning;
- support for a new Python version; removal of a Python version after its
  end of life, announced in the previous release.

**Patch** (1.0.1): fixes that change no public signature. Every regression
gives bit-for-bit identical output (`float.hex`), except for the fix of a
**wrong certificate**: an enclosure that does not contain the true value, or
a decision that does not hold. Such a fix is released as soon as possible,
even if it changes results, and is stated first in its changelog entry.

Within one version, with the same python-flint and the same banks, results
are reproducible bit for bit; the regression suite checks it on every
platform of the continuous integration.

## Banks and caches

A 1.x release reads every bank written to the store by an earlier 1.x
release (prepared or fetched), or refuses it with `IntegrityError` and its
remedy. It never reads a bank under a meaning other than the one it was
made with: the generator name and version are part of the bank's identity,
and the source digests accepted for each version are listed in the package
([CONTRIBUTING.md](../CONTRIBUTING.md#generated-bank-compatibility)). The
published bank set pinned in a release remains valid for that release.

## Deprecation

- A public name, parameter or behaviour to be removed is first deprecated in
  a minor release. It keeps working and emits a `DeprecationWarning`,
  attributed to the caller's line, that names the replacement and the first
  version that may remove it. The changelog lists it under "Deprecated",
  and [API.md](API.md) marks it.
- It remains for at least one minor release and at least six months, and is
  removed only in a major release.
- Fail-closed comes first: a behaviour that can return a wrong certificate
  is corrected at once, without a deprecation period.
- Text meant for people (see above) changes without deprecation.

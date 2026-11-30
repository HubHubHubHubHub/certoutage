# Stability, versions and deprecation

This page says what the public API of certoutage is, which exceptions it
raises, and what a version number promises. The rules on versions apply
from release 1.0.0; until then they are the target, and every 0.x release
already lists in the [changelog](../CHANGELOG.md) anything that could break
existing code.

`tests/unit/test_public_api.py` records the shape of the public API: names,
signatures with their defaults and annotations, dataclass fields and
options, the option and status values, the keys of `Contract.parameters`,
the exception hierarchy and the class of a sample of refusals. A change to
any of these fails that test until the record, this page and the changelog
are updated together. The behaviour (values actually returned, order of
rows, environment variables, bank store) is checked by the rest of the
suite ([GUARANTEES.md](GUARANTEES.md)).

## The public API

The public API is **exactly the names in `certoutage.__all__`, imported from
`certoutage` itself**:

| Group | Names |
|---|---|
| Inputs | `Model` (with `Model.from_link`), `Numerics`, `SNRGrid` |
| Queries | `outage_enclosure`, `floor`, `required_snr`, `compare_approximations`, `largest_interferer_bound`, `threshold_difference`, `clear_cache` |
| Results | `Enclosure` (with `as_dict`, `format`), `SNRDecision` (with the `contract` property), `ComparisonRow`, `ThresholdDifference` (with `format`), `Contract` |
| Banks | `prepare`, `fetch_banks`, `PreparedBank` |
| Exceptions | `CertoutageError`, `CertificationError`, `IntegrityError`, `BankNotAvailable`, `BankDownloadError` |
| Type aliases | `Gain`, `Interference`, `Status`, `Scalar` |

For each of these, the public part is:

- for functions and methods: the parameter names, the order of the
  parameters that can be passed by position, and the default values;
- for the input classes: the field names and default values. `Model` and
  `Numerics` are built with keyword arguments only (their field order is
  not public); `SNRGrid(start, stop, step)` also accepts positions;
- the type aliases: the values of `Gain`, `Interference` and `Status`, and
  the types of `Scalar`. A value or a type may be added in a minor release
  (a `match` over `Status` should keep a default case);
- for every public dataclass (all are frozen): the names of the fields, and
  the documented meaning of each **read** field (see the table below);
- the documented behaviour in [API.md](API.md) and [CONTRACT.md](CONTRACT.md),
  including the order of the six rows of `compare_approximations` and the
  `[lower, upper]` form of the `format` methods;
- `certoutage.__version__`;
- the environment variables `CERTOUTAGE_CACHE_DIR`, `CERTOUTAGE_OFFLINE` (any
  nonempty value other than `0` forbids downloads) and `CERTOUTAGE_BANKS_URL`,
  and the use of `XDG_CACHE_HOME`;
- the bank store on disk: `<cache>/generated/` and `<cache>/fetched/`, with
  schema-1 descriptors (see *Banks and caches* below).

**Result objects are made by the package.** `Contract`, `Enclosure`,
`SNRDecision`, `ComparisonRow`, `ThresholdDifference` and `PreparedBank` are
returned by queries; reading their fields is public, building them yourself
is not. A result built by hand is not validated as a result of the package
would be (a hand-built `Contract` carries the default assumptions of the
Letter's model, whatever model it is meant for), and its construction
(field order, defaults) may change in a minor release. Fields may be added
to results in a minor release.

Fields of the results:

| Kind | Fields |
|---|---|
| Numbers and machine-readable values | `Enclosure.lower`, `upper`; `SNRDecision.status`, `lower_db`, `upper_db`, `undecided_points`, `target` (a decimal string); `ComparisonRow.diagnostic`; `ThresholdDifference.lower`, `upper`; `Contract.source`, `precision_bits`, `bank_precision_bits`, `banks` (pairs of a bank name and its SHA-256 digest), `parameters` (pairs of a key and a canonical string; the keys are fixed, and `interference` is `J_max` for `largest_interferer_bound`); `PreparedBank` (all fields) |
| Nested results | `SNRDecision.floor`, `SNRDecision.contract`, `ComparisonRow.floor`, `ComparisonRow.decision`, `Enclosure.contract` |
| Text meant for people | `Contract.quantity`, `assumptions`, `notes`, `interval_library` (it names the interval engine, for instance `python-flint 0.9.0 / Arb-Acb`); `SNRDecision.reason`, `scope`; `ComparisonRow.label` |

Text meant for people, like exception and warning messages, may change in
any release: do not parse it. Two facts are today available only as text:
the cause of an `inconclusive` decision (in `reason`) and which row of
`compare_approximations` is which (in `label`; use the documented row
order).

Not public, and free to change in any release:

- the modules `certoutage.api` and `certoutage.models`, which hold the
  implementation: import from `certoutage`, not from them. Their other
  names (`DEFAULT_NUMERICS`, `DEFAULT_GRID`, `SIZES`, `N_RANGE`, `decimal`)
  are internal;
- every module or name that starts with an underscore, for instance
  `certoutage._fetch.MIRRORS` (the default bank locations, which
  [API.md](API.md) lists for information; choose a location with `url=` or
  `CERTOUTAGE_BANKS_URL`) and the audit hooks;
- the scripts in `tools/` and the environment variables used only by the
  tests ([CONTRIBUTING.md](../CONTRIBUTING.md)).

## Exceptions

```
Exception
└── CertoutageError
    ├── CertificationError      (also an ArithmeticError)
    ├── IntegrityError          (also a RuntimeError)
    └── BankNotAvailable        (also a LookupError)
        └── BankDownloadError
```

- `CertificationError`: an internal certification check failed, or an
  enclosure is not a probability interval. No result is returned
  (fail-closed). It is not expected in normal use: please report it. The
  checks inside the package raise `ArithmeticError`; the public queries and
  `prepare` pass it on as `CertificationError`, with the original exception
  as its cause (`__cause__`).
- `IntegrityError`: a bank, a manifest, a descriptor or a downloaded file
  failed verification, or a prepared bank was made by generator code that
  this version does not accept. No result is produced from it.
- `BankNotAvailable`: a bank that a query or a preparation needs is absent.
  For a query or `prepare`, the message names a call that provides it
  (`fetch_banks(N)` or `prepare(...)`).
- `BankDownloadError`: an explicit retrieval failed before verified content
  was available: offline mode, a refused URL scheme, a missing local
  directory, network, TLS, redirects, missing `lzma`.

Invalid arguments of the public functions and of the input classes raise
built-in exceptions:

- `ValueError` for an argument whose value is invalid: outside the
  documented scope, an option that is not listed, a number given as a
  boolean (NumPy booleans included), a float where an exact integer is
  required (`int` and NumPy integers are exact integers), an unreadable number,
  a URL or a directory of the wrong type, or a combination that is not
  covered (for instance Chernoff with m = 2).
- `TypeError` for an argument that must be a certoutage object (`Model`,
  `Numerics`, `SNRGrid`, `SNRDecision`) or a boolean flag (`dry_run`,
  `fetch`) and is not, for a keyword argument that is not accepted (as
  Python does, and for `d1` / `d2` in `Model.from_link`), and for an
  argument passed by position where only a keyword is accepted.

`fetch_banks` issues a `RuntimeWarning` when it preserves an existing valid
bank whose bytes differ from the published set.

To catch everything the package raises on purpose:

```python
from certoutage import CertoutageError, outage_enclosure

try:
    result = outage_enclosure(model, 1, 20)
except CertoutageError as error:   # bank absent, corrupt or not downloaded; failed certification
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

**Major** (2.0.0): removing or renaming a public name, parameter or read
field; changing a default; reordering positional parameters of a function
or of `SNRGrid`; changing the meaning of an option, a field or a
result; changing the exception class of a documented refusal (other than to
a subclass); changing the layout of the bank store or the descriptor
schema so that banks written by an earlier 1.x release are no longer found.

**Minor** (1.1.0):

- additions: names, keyword-only parameters whose default keeps the earlier
  behaviour, fields of `Model` or `Numerics` whose default keeps the earlier
  behaviour, result fields, option values, a wider accepted scope;
- deprecations (below);
- numerical changes: an enclosure may become wider, declared in
  [LOGIC_CHANGES.md](LOGIC_CHANGES.md); it may become narrower only with a
  new argument (a proof or a sharper certified bound), never on numerical
  agreement alone;
- a new python-flint pin, under the [dependency
  policy](../CONTRIBUTING.md#dependency-policy);
- a new generator version for prepared banks (see *Banks and caches*);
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

The store keeps its layout and its descriptor schema throughout 1.x. A bank
is never read under a meaning other than the one it was made with: the
generator name and version are part of the bank's identity (its stored
name), and the source digests accepted for each version are listed in the
package
([CONTRIBUTING.md](../CONTRIBUTING.md#generated-bank-compatibility)).

- Within one generator version, a 1.x release reads the banks prepared or
  fetched by earlier 1.x releases. A prepared bank whose recorded source
  digest is not accepted raises `IntegrityError`, with its remedy.
- A minor release may introduce a new generator version. Banks made under
  the earlier version keep their own names, so they are simply not found:
  a query raises `BankNotAvailable`, whose message names `fetch_banks(N)`
  and the `prepare(...)` call that makes them again. They are never read as
  banks of the new version.
- The published bank set pinned in a release remains valid for that release.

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

"""Physical model, numerical settings and immutable public results."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import math
import numbers
import operator
from typing import Any, Literal

import flint
import numpy as np

from ._banks import CertificationError

Scalar = str | int | float | Decimal
Gain = Literal["exact", "eq3", "chernoff"]
Interference = Literal["PPP", "Gamma", "mean", "none"]
Status = Literal["feasible", "excluded", "inconclusive"]
SIZES = (8, 12, 16, 20, 24, 32, 48, 64)
N_RANGE = (8, 64)


def _integer(value: object) -> int | None:
    """An exact integer (int, or another numbers.Integral such as numpy.int64) as an int; None otherwise.

    Booleans, Python's or NumPy's, are never integers here.
    """
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, numbers.Integral):
        return None
    return operator.index(value)


def _plain(dec: Decimal) -> str:
    """Unique spelling of a finite decimal; no operation here reads the decimal context."""
    if dec.is_zero():
        return "0"
    sign, digits, exponent = dec.as_tuple()
    digits = list(digits)
    while digits[-1] == 0:
        digits.pop()
        exponent += 1
    if exponent > 0:                 # lam <= 10: only 10 itself comes here
        digits += [0] * exponent
        exponent = 0
    return str(Decimal((sign, tuple(digits), exponent)))


def decimal(value: Scalar, name: str) -> Decimal:
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(f"{name}: a finite real number is required, not a boolean")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{name}: invalid real number ({value!r})") from exc
    if not result.is_finite():
        raise ValueError(f"{name} must be finite")
    return result


def _bounded(dec: Decimal, name: str) -> Decimal:
    """Bound decimal exponents before any potentially large exact conversion."""
    if dec.is_zero():
        return Decimal(0)
    if not -4000 <= dec.adjusted() <= 4000:
        raise ValueError(f"{name}: decimal adjusted exponent must lie in [-4000, 4000]")
    return dec


def _fraction(value: Scalar | Fraction, name: str) -> Fraction:
    """Read exact rationals; floats denote their shortest decimal spelling."""
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (str, numbers.Integral, float, Decimal,
                                                                     Fraction)):
        raise ValueError(f"{name}: a finite real number is required, not {value!r}")
    if isinstance(value, numbers.Integral):
        value = operator.index(value)
    try:
        if isinstance(value, (float, Decimal)) or (isinstance(value, str) and "/" not in value):
            return Fraction(_bounded(decimal(value, name), name))
        return Fraction(value)
    except (InvalidOperation, ValueError, TypeError, ZeroDivisionError, OverflowError) as exc:
        raise ValueError(f"{name}: invalid finite rational number ({value!r})") from exc


def _coefficient(value: Scalar | Fraction, name: str, *, gain: bool = False) -> str:
    if not gain and ((isinstance(value, str) and value == "inf") or
                     (isinstance(value, float) and value == math.inf)):
        return "inf"
    rational = _fraction(value, name)
    if (gain and rational == 0) or Fraction(1, 10**12) <= rational <= 10**12:
        return str(rational)
    domain = "0 or [1e-12, 1e12]" if gain else "[1e-12, 1e12] or +infinity"
    raise ValueError(f"{name} must lie in {domain}")


@dataclass(frozen=True, kw_only=True)
class Model:
    """Thermal RIS model, with the Letter's link coefficients as defaults.

    Built with keyword arguments only. Exact integers are int or NumPy
    integers, stored as int; booleans are refused.
    N is the number of RIS elements PER user. user selects d1 or d2.
    m=1: Rayleigh; m=2 or 3: Nakagami with unit mean power.
    lam is the normalized intensity lambda' * R0**2; R0 stays fixed at 1.
    d1, d2 and g are canonical exact rational strings. Finite d lies in
    [1e-12, 1e12]; d="inf" denotes infeasible allocation. g is zero or in
    [1e-12, 1e12]. lam=0 or g=0 removes interference. Thermal constants stay
    fixed. from_link computes d1 and d2 from powers, thresholds and gains.
    eta is an exact decimal in [2.1, 8], stored as int 3 or 4 at those
    values and otherwise as a decimal string without trailing zeros.
    lam is stored as a canonical decimal string ("0.10" and 0.1 give "0.1",
    10.0 gives "10", any zero gives "0"); its adjusted exponent is bounded.
    """

    N: int = 24
    lam: Scalar = "0.1"
    eta: int | Scalar = 4
    convention: Literal["C-TX", "C-INR"] = "C-TX"
    m: int = 1
    R0: Scalar = 1
    d1: Scalar | Fraction = "80/3"
    d2: Scalar | Fraction = 160
    g: Scalar | Fraction = 1

    def __post_init__(self) -> None:
        N = _integer(self.N)
        if N is None or not N_RANGE[0] <= N <= N_RANGE[1]:
            raise ValueError(f"N must be an exact integer in [8, 64], not a float or a boolean; "
                             f"sizes outside {SIZES} require certoutage.prepare(model)")
        object.__setattr__(self, "N", N)
        m = _integer(self.m)
        if m is None or m not in (1, 2, 3):
            raise ValueError("m must be 1 (Rayleigh), 2 or 3 (covered Nakagami)")
        object.__setattr__(self, "m", m)
        eta = _bounded(decimal(self.eta, "eta"), "eta")
        if not Decimal("2.1") <= eta <= 8:
            raise ValueError("eta must lie in [2.1, 8] in this release")
        spelling = format(eta, "f")
        canonical_eta = int(eta) if eta in (3, 4) else (
            spelling.rstrip("0").rstrip(".") if "." in spelling else spelling)
        object.__setattr__(self, "eta", canonical_eta)
        if not isinstance(self.convention, str) or self.convention not in ("C-TX", "C-INR"):
            raise ValueError("convention must be 'C-TX' or 'C-INR'")
        lam = decimal(self.lam, "lam")
        if not 0 <= lam <= 10:
            raise ValueError("lam must lie in [0, 10] in this release; a small intensity may give a wide interval")
        lam = _bounded(lam, "lam")
        if decimal(self.R0, "R0") != 1:
            raise ValueError("R0=1 is fixed by the normalization of the Letter")
        object.__setattr__(self, "lam", _plain(lam))
        object.__setattr__(self, "R0", 1)
        for name in ("d1", "d2", "g"):
            object.__setattr__(self, name, _coefficient(getattr(self, name), name, gain=name == "g"))

    @classmethod
    def from_link(cls, *, p1: Scalar | Fraction = "0.3", p2: Scalar | Fraction = "0.7",
                  theta1: Scalar | Fraction = 1, theta2: Scalar | Fraction | None = None,
                  ell1: Scalar | Fraction = "1/8", ell2: Scalar | Fraction = "1/64",
                  **fields: Any) -> Model:
        """Compute the perfect-SIC link exactly, with one threshold per user.

        All link inputs must be finite and strictly positive. theta2=None
        uses theta1. If p2-theta2*p1 <= 0, both coefficients are "inf".
        Other Model fields may be supplied, except d1 and d2.
        """
        if "d1" in fields or "d2" in fields:
            raise TypeError("from_link computes d1 and d2; do not supply them in fields")
        values = {}
        for name, value in (("p1", p1), ("p2", p2), ("theta1", theta1),
                            ("theta2", theta1 if theta2 is None else theta2),
                            ("ell1", ell1), ("ell2", ell2)):
            values[name] = _fraction(value, name)
            if values[name] <= 0:
                raise ValueError(f"{name} must be finite and strictly positive")
        margin = values["p2"] - values["theta2"] * values["p1"]
        if margin <= 0:
            return cls(d1="inf", d2="inf", **fields)
        c2 = values["theta2"] / margin
        c1 = max(values["theta1"] / values["p1"], c2)
        d1 = _coefficient(c1 / values["ell1"], "d1 derived from c1/ell1")
        d2 = _coefficient(c2 / values["ell2"], "d2 derived from c2/ell2")
        return cls(d1=d1, d2=d2, **fields)


@dataclass(frozen=True, kw_only=True)
class Numerics:
    """Precision of the queries; the provided banks remain certified at 160 bits.

    Built with keyword arguments only.
    """

    precision_bits: int = 160
    ppp_dft_power: int = 18
    bank_policy: Literal["auto", "fresh"] = "auto"

    def __post_init__(self) -> None:
        bits = _integer(self.precision_bits)
        if bits is None or not 160 <= bits <= 1024:
            raise ValueError("precision_bits must be an integer between 160 and 1024")
        power = _integer(self.ppp_dft_power)
        if power is None or not 12 <= power <= 20:
            raise ValueError("ppp_dft_power must be an integer between 12 and 20")
        object.__setattr__(self, "precision_bits", bits)
        object.__setattr__(self, "ppp_dft_power", power)
        if self.bank_policy not in ("auto", "fresh"):
            raise ValueError("bank_policy must be 'auto' or 'fresh' (PPP and Gamma)")


@dataclass(frozen=True)
class SNRGrid:
    """Finite grid in dB; endpoints and step are multiples of 1/128 dB."""

    start: Scalar = -40
    stop: Scalar = 96
    step: Scalar = "0.0625"

    def __post_init__(self) -> None:
        a, b, h = (Fraction(_bounded(decimal(x, n), n)) for x, n in
                   ((self.start, "start"), (self.stop, "stop"), (self.step, "step")))
        if not -1000 <= a < b <= 1000 or h <= 0 or h > b - a:
            raise ValueError("grid: -1000 <= start < stop <= 1000 and 0 < step <= stop-start")
        if any((x * 128).denominator != 1 for x in (a, b, h)):
            raise ValueError("grid: start, stop and step must be exact multiples of 1/128 dB")
        if (b - a) % h:
            raise ValueError("stop-start must be a multiple of step")
        for n, x in (("start", a), ("stop", b), ("step", h)):
            # Bounded multiples of 1/128 are exactly representable in binary64.
            object.__setattr__(self, n, float(x))


def _interval_engine() -> str:
    """The interval library actually imported, read at run time (not the declared pin)."""
    return f"python-flint {flint.__version__} / Arb-Acb"


@dataclass(frozen=True)
class Contract:
    """Scope of the certificate, provenance and assumptions attached to a result."""

    quantity: str
    source: Literal["provided-banks", "mixed", "analytic", "provided-certificate", "generated-banks"]
    precision_bits: int
    banks: tuple[tuple[str, str], ...] = ()
    interval_library: str = field(default_factory=_interval_engine)
    bank_precision_bits: int = 160
    assumptions: tuple[str, ...] = (
        "independent amplitudes, thermal term and marked PPP",
        "W=(sum sqrt(E F))²(10+Z)²/101, Z standard normal",
        "powers E,F Exp(1) or Gamma(m,rate=m), covered integer m",
        "planar PPP outside R0=1; Exp(1) power marks",
        "d1=80/3, d2=160; perfect CSI and phase alignment",
        "numerical certificate of the model; no physical or latency guarantee",
    )
    notes: tuple[str, ...] = ()
    parameters: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Enclosure:
    """Outward binary64 bounds, with no implicit cosmetic rounding."""

    lower: float
    upper: float
    contract: Contract

    def __post_init__(self) -> None:
        if not (math.isfinite(self.lower) and math.isfinite(self.upper)
                and 0 <= self.lower <= self.upper <= 1):
            raise CertificationError(f"Invalid probability enclosure: {self.lower}, {self.upper}")

    def as_dict(self) -> dict[str, float]:
        """The two raw bounds, e.g. for the archive regressions."""
        return {"lower": self.lower, "upper": self.upper}

    def format(self, *, scale: Scalar = 1, places: int = 4) -> str:
        """Outward decimal display of the interval divided by scale."""
        s = _bounded(decimal(scale, "scale"), "scale")
        if s <= 0:
            raise ValueError("scale must be positive")
        places = _integer(places)
        if places is None or not 0 <= places <= 30:
            raise ValueError("places must be an integer between 0 and 30")
        # Exact rational division, followed by integer floor/ceiling: no
        # intermediate rounding can erase a strict inequality at a boundary.
        unit = Fraction(s) / 10 ** places
        lower = Fraction.from_float(self.lower) / unit
        upper = Fraction.from_float(self.upper) / unit
        lo = lower.numerator // lower.denominator
        hi = -(-upper.numerator // upper.denominator)

        def fixed(value: int) -> str:
            digits = format(Decimal(value), "f").zfill(places + 1)
            return digits[:-places] + "." + digits[-places:] if places else digits

        return f"[{fixed(lo)}, {fixed(hi)}]"


@dataclass(frozen=True)
class SNRDecision:
    """Decision at the target; lower_db may be -inf under left censoring."""

    status: Status
    lower_db: float | None
    upper_db: float | None
    floor: Enclosure
    reason: str
    undecided_points: int | None
    scope: str
    evaluation_contract: Contract | None = None
    target: str | None = None

    @property
    def contract(self) -> Contract:
        """Common contract of the evaluations that produced this decision."""
        return self.evaluation_contract or self.floor.contract


@dataclass(frozen=True)
class ComparisonRow:
    """One approximation row; the diagnostic is always relative to the exact PPP."""

    label: str
    floor: Enclosure
    decision: SNRDecision
    diagnostic: Literal["falsely feasible", "masked"] | None = None


@dataclass(frozen=True)
class ThresholdDifference:
    """Enclosure in dB of a direct difference of finite thresholds."""

    lower: float
    upper: float

    def format(self, *, places: int = 4) -> str:
        """Outward decimal display, including on fine grids."""
        places = _integer(places)
        if places is None or not 0 <= places <= 30:
            raise ValueError("places must be an integer between 0 and 30")
        # Exact rational scaling, then integer floor/ceiling, as in Enclosure.format:
        # independent of the caller's decimal context, traps included.
        scaled_lower = Fraction.from_float(self.lower) * 10 ** places
        scaled_upper = Fraction.from_float(self.upper) * 10 ** places
        lo = scaled_lower.numerator // scaled_lower.denominator
        hi = -(-scaled_upper.numerator // scaled_upper.denominator)

        def fixed(value: int, source: float) -> str:
            # The sign follows the binary64 value, as Decimal.quantize did (-0.0 gives "-0.0…").
            digits = str(abs(value)).zfill(places + 1)
            body = digits[:-places] + "." + digits[-places:] if places else digits
            return ("-" if math.copysign(1.0, source) < 0 else "") + body

        return f"[{fixed(lo, self.lower)}, {fixed(hi, self.upper)}]"

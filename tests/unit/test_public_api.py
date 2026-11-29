"""The shape of the public API, recorded (docs/STABILITY.md).

If one of these tests fails, the public API has changed. That is allowed
only together with an entry in CHANGELOG.md and, after 1.0, under the
versioning rules of docs/STABILITY.md: additions in a minor release;
removals, renamings, reordered positional parameters, changed defaults or
changed meanings only in a major release, after a deprecation period.
Update the records below in the same change.
"""
from __future__ import annotations

import dataclasses
import inspect
import pickle
import typing

import pytest

import certoutage
from certoutage import (BankDownloadError, BankNotAvailable, CertoutageError, Enclosure,
                        IntegrityError, Model, SNRDecision, ThresholdDifference, threshold_difference)

REQUIRED = "<required>"
NUMERICS = "Numerics(precision_bits=160, ppp_dft_power=18, bank_policy='auto')"
GRID = "SNRGrid(start=-40.0, stop=96.0, step=0.0625)"

PUBLIC_NAMES = {
    "Model", "Numerics", "SNRGrid", "Contract", "Enclosure", "SNRDecision", "ComparisonRow",
    "ThresholdDifference", "PreparedBank",
    "outage_enclosure", "floor", "required_snr", "compare_approximations",
    "largest_interferer_bound", "threshold_difference", "clear_cache", "prepare", "fetch_banks",
    "CertoutageError", "IntegrityError", "BankNotAvailable", "BankDownloadError",
}

# (name, kind, default): kind "pk" = positional or keyword, "kw" = keyword-only,
# "var" = *args, "varkw" = **kwargs.
FUNCTIONS = {
    "outage_enclosure": (("model", "pk", REQUIRED), ("user", "pk", REQUIRED), ("snr_db", "pk", REQUIRED),
                         ("gain", "kw", "'exact'"), ("interference", "kw", "'PPP'"),
                         ("numerics", "kw", NUMERICS)),
    "floor": (("model", "pk", REQUIRED), ("user", "pk", REQUIRED), ("gain", "kw", "'exact'"),
              ("interference", "kw", "'PPP'"), ("numerics", "kw", NUMERICS)),
    "required_snr": (("model", "pk", REQUIRED), ("user", "pk", REQUIRED), ("target", "pk", REQUIRED),
                     ("grid", "pk", GRID), ("gain", "kw", "'exact'"), ("interference", "kw", "'PPP'"),
                     ("numerics", "kw", NUMERICS)),
    "compare_approximations": (("model", "pk", REQUIRED), ("user", "pk", REQUIRED),
                               ("target", "pk", REQUIRED), ("grid", "kw", GRID),
                               ("numerics", "kw", NUMERICS)),
    "largest_interferer_bound": (("model", "pk", REQUIRED), ("user", "pk", REQUIRED),
                                 ("numerics", "kw", NUMERICS)),
    "threshold_difference": (("a", "pk", REQUIRED), ("b", "pk", REQUIRED)),
    "clear_cache": (),
    "prepare": (("model", "pk", REQUIRED), ("gain", "kw", "'exact'"), ("dry_run", "kw", "False"),
                ("fetch", "kw", "False")),
    "fetch_banks": (("sizes", "var", REQUIRED), ("url", "kw", "None"), ("directory", "kw", "None"),
                    ("timeout", "kw", "60.0")),
}

METHODS = {
    (Model, "from_link"): (("p1", "kw", "'0.3'"), ("p2", "kw", "'0.7'"), ("theta1", "kw", "1"),
                           ("theta2", "kw", "None"), ("ell1", "kw", "'1/8'"), ("ell2", "kw", "'1/64'"),
                           ("fields", "varkw", REQUIRED)),
    (Enclosure, "as_dict"): (("self", "pk", REQUIRED),),
    (Enclosure, "format"): (("self", "pk", REQUIRED), ("scale", "kw", "1"), ("places", "kw", "4")),
    (ThresholdDifference, "format"): (("self", "pk", REQUIRED), ("places", "pk", "4")),
}

# Field order is frozen (positional construction). TEXT marks a default made
# of human-readable text, which is not part of the API.
TEXT = "<text>"
FACTORY = "<factory>"
DATACLASSES = {
    "Model": (("N", "24"), ("lam", "'0.1'"), ("eta", "4"), ("convention", "'C-TX'"), ("m", "1"),
              ("R0", "1"), ("d1", "'80/3'"), ("d2", "160"), ("g", "1")),
    "Numerics": (("precision_bits", "160"), ("ppp_dft_power", "18"), ("bank_policy", "'auto'")),
    "SNRGrid": (("start", "-40"), ("stop", "96"), ("step", "'0.0625'")),
    "Contract": (("quantity", REQUIRED), ("source", REQUIRED), ("precision_bits", REQUIRED),
                 ("banks", "()"), ("interval_library", FACTORY), ("bank_precision_bits", "160"),
                 ("assumptions", TEXT), ("notes", "()"), ("parameters", "()")),
    "Enclosure": (("lower", REQUIRED), ("upper", REQUIRED), ("contract", REQUIRED)),
    "SNRDecision": (("status", REQUIRED), ("lower_db", REQUIRED), ("upper_db", REQUIRED),
                    ("floor", REQUIRED), ("reason", REQUIRED), ("undecided_points", REQUIRED),
                    ("scope", REQUIRED), ("evaluation_contract", "None"), ("target", "None")),
    "ComparisonRow": (("label", REQUIRED), ("floor", REQUIRED), ("decision", REQUIRED),
                      ("diagnostic", "None")),
    "ThresholdDifference": (("lower", REQUIRED), ("upper", REQUIRED)),
    "PreparedBank": (("logical", REQUIRED), ("stored_name", REQUIRED), ("origin", REQUIRED),
                     ("sha256", REQUIRED), ("bytes", REQUIRED), ("seconds", "0.0"),
                     ("estimated_seconds", "(0.0, 0.0)")),
}

# Machine-readable option and status values.
LITERALS = {
    ("Model", "convention"): ("C-TX", "C-INR"),
    ("Numerics", "bank_policy"): ("auto", "fresh"),
    ("Contract", "source"): ("provided-banks", "mixed", "analytic", "provided-certificate",
                             "generated-banks"),
    ("SNRDecision", "status"): ("feasible", "excluded", "inconclusive"),
    ("ComparisonRow", "diagnostic"): ("falsely feasible", "masked"),
    ("PreparedBank", "origin"): ("embedded", "cached", "generated", "fetched", "missing"),
}
OPTIONS = {"gain": ("exact", "eq3", "chernoff"), "interference": ("PPP", "Gamma", "mean", "none")}

KINDS = {inspect.Parameter.POSITIONAL_OR_KEYWORD: "pk", inspect.Parameter.KEYWORD_ONLY: "kw",
         inspect.Parameter.VAR_POSITIONAL: "var", inspect.Parameter.VAR_KEYWORD: "varkw",
         inspect.Parameter.POSITIONAL_ONLY: "po"}


def _parameters(function):
    return tuple((name, KINDS[p.kind], REQUIRED if p.default is inspect.Parameter.empty else repr(p.default))
                 for name, p in inspect.signature(function).parameters.items())


def test_public_names_are_exactly_recorded():
    assert set(certoutage.__all__) == PUBLIC_NAMES
    assert len(certoutage.__all__) == len(PUBLIC_NAMES)
    for name in PUBLIC_NAMES:
        assert hasattr(certoutage, name), name
    assert set(FUNCTIONS) | set(DATACLASSES) | {
        "CertoutageError", "IntegrityError", "BankNotAvailable", "BankDownloadError"} == PUBLIC_NAMES


@pytest.mark.parametrize("name", sorted(FUNCTIONS))
def test_function_signatures_are_recorded(name):
    function = getattr(certoutage, name)
    assert _parameters(function) == FUNCTIONS[name]
    hints = typing.get_type_hints(function)
    unannotated = [p for p in inspect.signature(function).parameters if p not in hints]
    assert unannotated == [] and "return" in hints, name


@pytest.mark.parametrize("owner, name", sorted(METHODS, key=lambda key: (key[0].__name__, key[1])))
def test_method_signatures_are_recorded(owner, name):
    assert _parameters(getattr(owner, name)) == METHODS[(owner, name)]


@pytest.mark.parametrize("name", sorted(DATACLASSES))
def test_dataclass_fields_are_recorded_and_frozen(name):
    cls = getattr(certoutage, name)
    assert dataclasses.is_dataclass(cls) and cls.__dataclass_params__.frozen
    fields = []
    for field, (_, recorded) in zip(dataclasses.fields(cls), DATACLASSES[name]):
        if field.default is not dataclasses.MISSING:
            default = TEXT if recorded == TEXT else repr(field.default)
        elif field.default_factory is not dataclasses.MISSING:
            default = FACTORY
        else:
            default = REQUIRED
        fields.append((field.name, default))
    assert len(dataclasses.fields(cls)) == len(DATACLASSES[name])
    assert tuple(fields) == DATACLASSES[name]
    assert isinstance(SNRDecision.__dict__["contract"], property)


def test_option_and_status_values_are_recorded():
    for (owner, field), values in LITERALS.items():
        hint = typing.get_type_hints(getattr(certoutage, owner))[field]
        args = typing.get_args(hint)
        if type(None) in args:        # Optional[Literal[...]]
            args = typing.get_args(next(a for a in args if a is not type(None)))
        assert args == values, (owner, field)
    hints = typing.get_type_hints(certoutage.outage_enclosure)
    for option, values in OPTIONS.items():
        assert typing.get_args(hints[option]) == values


def test_exception_hierarchy():
    for cls in (IntegrityError, BankNotAvailable, BankDownloadError):
        assert issubclass(cls, CertoutageError)
    # The built-in bases of 0.4.0 are kept: existing handlers still catch.
    assert issubclass(IntegrityError, RuntimeError)
    assert issubclass(BankNotAvailable, LookupError)
    assert issubclass(BankDownloadError, BankNotAvailable)
    assert not issubclass(IntegrityError, LookupError)
    assert not issubclass(BankNotAvailable, RuntimeError)
    assert CertoutageError.__bases__ == (Exception,)
    for cls in (CertoutageError, IntegrityError, BankNotAvailable, BankDownloadError):
        error = pickle.loads(pickle.dumps(cls("message")))
        assert type(error) is cls and str(error) == "message"


_M = Model()
_E = Enclosure(0.1, 0.2, certoutage.Contract("q", "analytic", 160))
_D = SNRDecision("feasible", 1.0, 2.0, _E, "r", 0, "s", None, "0.1")

# Malformed calls and the class of their refusal (docs/STABILITY.md,
# "Exceptions"). Each one is refused before any bank is read or downloaded.
REFUSALS = [
    ("Model(N=True)", lambda: Model(N=True), ValueError),
    ("Model(N=24.0)", lambda: Model(N=24.0), ValueError),
    ("Model(N=7)", lambda: Model(N=7), ValueError),
    ("Model(m=4)", lambda: Model(m=4), ValueError),
    ("Model(lam=[1])", lambda: Model(lam=[1]), ValueError),
    ("Model(lam=None)", lambda: Model(lam=None), ValueError),
    ("Model(eta='7/2')", lambda: Model(eta="7/2"), ValueError),
    ("Model(convention=['C-TX'])", lambda: Model(convention=["C-TX"]), ValueError),
    ("Model(convention={})", lambda: Model(convention={}), ValueError),
    ("Model(d1=None)", lambda: Model(d1=None), ValueError),
    ("Model(d1='-inf')", lambda: Model(d1="-inf"), ValueError),
    ("Model(g='inf')", lambda: Model(g="inf"), ValueError),
    ("Model(R0=2)", lambda: Model(R0=2), ValueError),
    ("Model(foo=1)", lambda: Model(foo=1), TypeError),
    ("Model.from_link(d1=1)", lambda: Model.from_link(d1=1), TypeError),
    ("Model.from_link(p1=0)", lambda: Model.from_link(p1=0), ValueError),
    ("Model.from_link(p1=None)", lambda: Model.from_link(p1=None), ValueError),
    ("Numerics(precision_bits=True)", lambda: certoutage.Numerics(precision_bits=True), ValueError),
    ("Numerics(bank_policy=[])", lambda: certoutage.Numerics(bank_policy=[]), ValueError),
    ("SNRGrid(step=0)", lambda: certoutage.SNRGrid(step=0), ValueError),
    ("SNRGrid(start=None)", lambda: certoutage.SNRGrid(start=None), ValueError),
    ("SNRGrid(step='0.001')", lambda: certoutage.SNRGrid(step="0.001"), ValueError),
    ("outage_enclosure(None, 1, 20)", lambda: certoutage.outage_enclosure(None, 1, 20), TypeError),
    ("outage_enclosure(M, 3, 20)", lambda: certoutage.outage_enclosure(_M, 3, 20), ValueError),
    ("outage_enclosure(M, 1.0, 20)", lambda: certoutage.outage_enclosure(_M, 1.0, 20), ValueError),
    ("outage_enclosure(M, True, 20)", lambda: certoutage.outage_enclosure(_M, True, 20), ValueError),
    ("outage_enclosure(M, 1, None)", lambda: certoutage.outage_enclosure(_M, 1, None), ValueError),
    ("outage_enclosure(M, 1, inf)", lambda: certoutage.outage_enclosure(_M, 1, float("inf")), ValueError),
    ("outage_enclosure(M, 1, '20dB')", lambda: certoutage.outage_enclosure(_M, 1, "20dB"), ValueError),
    ("outage_enclosure(gain=[])", lambda: certoutage.outage_enclosure(_M, 1, 20, gain=[]), ValueError),
    ("outage_enclosure(gain='gauss')", lambda: certoutage.outage_enclosure(_M, 1, 20, gain="gauss"), ValueError),
    ("outage_enclosure(interference='GAMMA')",
     lambda: certoutage.outage_enclosure(_M, 1, 20, interference="GAMMA"), ValueError),
    ("outage_enclosure(numerics=None)", lambda: certoutage.outage_enclosure(_M, 1, 20, numerics=None), TypeError),
    ("outage_enclosure(M, 1, 20, 'exact')", lambda: certoutage.outage_enclosure(_M, 1, 20, "exact"), TypeError),
    ("floor(gain=None)", lambda: certoutage.floor(_M, 1, gain=None), ValueError),
    ("required_snr(M, 1, 0)", lambda: certoutage.required_snr(_M, 1, 0), ValueError),
    ("required_snr(M, 1, True)", lambda: certoutage.required_snr(_M, 1, True), ValueError),
    ("required_snr(grid=None)", lambda: certoutage.required_snr(_M, 1, "1e-3", grid=None), TypeError),
    ("required_snr(grid=tuple)", lambda: certoutage.required_snr(_M, 1, "1e-3", (0, 10, 1)), TypeError),
    ("compare_approximations(grid=None)",
     lambda: certoutage.compare_approximations(_M, 1, "1e-3", grid=None), TypeError),
    ("compare_approximations(M, 1, 2)", lambda: certoutage.compare_approximations(_M, 1, 2), ValueError),
    ("largest_interferer_bound(M, 0)", lambda: certoutage.largest_interferer_bound(_M, 0), ValueError),
    ("largest_interferer_bound(numerics=1)",
     lambda: certoutage.largest_interferer_bound(_M, 1, numerics=1), TypeError),
    ("threshold_difference(None, None)", lambda: threshold_difference(None, None), TypeError),
    ("threshold_difference(D, E)", lambda: threshold_difference(_D, _E), TypeError),
    ("threshold_difference(D, D) without parameters", lambda: threshold_difference(_D, _D), ValueError),
    ("Enclosure.format(scale=0)", lambda: _E.format(scale=0), ValueError),
    ("Enclosure.format(scale=True)", lambda: _E.format(scale=True), ValueError),
    ("Enclosure.format(places=True)", lambda: _E.format(places=True), ValueError),
    ("Enclosure.format(places=2.0)", lambda: _E.format(places=2.0), ValueError),
    ("ThresholdDifference.format(-1)", lambda: ThresholdDifference(0.0, 1.0).format(-1), ValueError),
    ("prepare(None)", lambda: certoutage.prepare(None), TypeError),
    ("prepare(gain='x')", lambda: certoutage.prepare(_M, gain="x"), ValueError),
    ("prepare(dry_run=1)", lambda: certoutage.prepare(_M, dry_run=1), TypeError),
    ("prepare(fetch='yes')", lambda: certoutage.prepare(_M, fetch="yes"), TypeError),
    ("prepare(Model(m=2), gain='chernoff')", lambda: certoutage.prepare(Model(m=2), gain="chernoff"), ValueError),
    ("fetch_banks()", lambda: certoutage.fetch_banks(), ValueError),
    ("fetch_banks(True)", lambda: certoutage.fetch_banks(True), ValueError),
    ("fetch_banks(7)", lambda: certoutage.fetch_banks(7), ValueError),
    ("fetch_banks('8')", lambda: certoutage.fetch_banks("8"), ValueError),
    ("fetch_banks(8, timeout=0)", lambda: certoutage.fetch_banks(8, timeout=0), ValueError),
    ("fetch_banks(8, timeout=True)", lambda: certoutage.fetch_banks(8, timeout=True), ValueError),
    ("fetch_banks(8, url=..., directory=...)",
     lambda: certoutage.fetch_banks(8, url="https://example.org", directory="d"), ValueError),
    ("fetch_banks(8, foo=1)", lambda: certoutage.fetch_banks(8, foo=1), TypeError),
    ("clear_cache(1)", lambda: certoutage.clear_cache(1), TypeError),
]


@pytest.mark.parametrize("call, expected", [(f, e) for _, f, e in REFUSALS], ids=[n for n, _, _ in REFUSALS])
def test_refusal_classes_follow_the_documented_rule(call, expected):
    with pytest.raises(Exception) as caught:
        call()
    assert type(caught.value) is expected


def test_threshold_difference_refuses_other_objects_with_type_error():
    with pytest.raises(TypeError, match="SNRDecision"):
        threshold_difference(None, None)
    with pytest.raises(TypeError, match="SNRDecision"):
        threshold_difference(certoutage.ThresholdDifference(0.0, 1.0), certoutage.ThresholdDifference(0.0, 1.0))

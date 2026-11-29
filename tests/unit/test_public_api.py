"""The shape of the public API, recorded (docs/STABILITY.md).

If one of these tests fails, the public API has changed. That is allowed
only together with an entry in CHANGELOG.md and, after 1.0, under the
versioning rules of docs/STABILITY.md: additions in a minor release;
removals, renamings, reordered positional parameters, changed defaults or
changed meanings only in a major release, after a deprecation period.
Update the records below in the same change.

What is recorded here: public names; parameter names, kinds, defaults and
annotations; return annotations; dataclass options (frozen, eq, order,
unsafe_hash, match_args) and fields (name, order, default, annotation,
keyword-only); the type aliases; the option and status values of the annotations; the keys of
Contract.parameters; the exception hierarchy and the class of a sample of
refusals. Behaviour (the values actually emitted, the order of rows, the
environment variables, the bank store) is checked by the rest of the suite.
"""
from __future__ import annotations

import dataclasses
from decimal import Decimal, Inexact, Rounded, localcontext
import inspect
import pickle
import typing

import numpy as np
import pytest

import certoutage
from certoutage import (BankDownloadError, BankNotAvailable, CertificationError, CertoutageError, Contract,
                        Enclosure, IntegrityError, Model, Numerics, SNRDecision, ThresholdDifference,
                        threshold_difference)

REQUIRED = "<required>"
NUMERICS = "Numerics(precision_bits=160, ppp_dft_power=18, bank_policy='auto')"
GRID = "SNRGrid(start=-40.0, stop=96.0, step=0.0625)"
EXCEPTIONS = {"CertoutageError", "CertificationError", "IntegrityError", "BankNotAvailable", "BankDownloadError"}
# Type aliases of the annotations, with their values.
ALIASES = {"Gain": ("exact", "eq3", "chernoff"), "Interference": ("PPP", "Gamma", "mean", "none"),
           "Status": ("feasible", "excluded", "inconclusive"), "Scalar": (str, int, float, Decimal)}

# Parameters: (name, kind, default, annotation); kind "pk" = positional or
# keyword, "kw" = keyword-only, "var" = *args, "varkw" = **kwargs. Then the
# return annotation.
FUNCTIONS = {
    "outage_enclosure": ((("model", "pk", REQUIRED, "Model"), ("user", "pk", REQUIRED, "int"),
                          ("snr_db", "pk", REQUIRED, "Scalar"), ("gain", "kw", "'exact'", "Gain"),
                          ("interference", "kw", "'PPP'", "Interference"),
                          ("numerics", "kw", NUMERICS, "Numerics")), "Enclosure"),
    "floor": ((("model", "pk", REQUIRED, "Model"), ("user", "pk", REQUIRED, "int"),
               ("gain", "kw", "'exact'", "Gain"), ("interference", "kw", "'PPP'", "Interference"),
               ("numerics", "kw", NUMERICS, "Numerics")), "Enclosure"),
    "required_snr": ((("model", "pk", REQUIRED, "Model"), ("user", "pk", REQUIRED, "int"),
                      ("target", "pk", REQUIRED, "Scalar"), ("grid", "kw", GRID, "SNRGrid"),
                      ("gain", "kw", "'exact'", "Gain"), ("interference", "kw", "'PPP'", "Interference"),
                      ("numerics", "kw", NUMERICS, "Numerics")), "SNRDecision"),
    "compare_approximations": ((("model", "pk", REQUIRED, "Model"), ("user", "pk", REQUIRED, "int"),
                                ("target", "pk", REQUIRED, "Scalar"), ("grid", "kw", GRID, "SNRGrid"),
                                ("numerics", "kw", NUMERICS, "Numerics")), "tuple[ComparisonRow, ...]"),
    "largest_interferer_bound": ((("model", "pk", REQUIRED, "Model"), ("user", "pk", REQUIRED, "int"),
                                  ("numerics", "kw", NUMERICS, "Numerics")), "Enclosure"),
    "threshold_difference": ((("a", "pk", REQUIRED, "SNRDecision"), ("b", "pk", REQUIRED, "SNRDecision")),
                             "ThresholdDifference"),
    "clear_cache": ((), "None"),
    "prepare": ((("model", "pk", REQUIRED, "Model"), ("gain", "kw", "'exact'", "Gain"),
                 ("dry_run", "kw", "False", "bool"), ("fetch", "kw", "False", "bool")),
                "tuple[PreparedBank, ...]"),
    "fetch_banks": ((("sizes", "var", REQUIRED, "int | Model"), ("url", "kw", "None", "str | None"),
                     ("directory", "kw", "None", "str | os.PathLike[str] | None"),
                     ("timeout", "kw", "60.0", "float")), "tuple[PreparedBank, ...]"),
}

METHODS = {
    (Model, "from_link"): ((("p1", "kw", "'0.3'", "Scalar | Fraction"), ("p2", "kw", "'0.7'", "Scalar | Fraction"),
                            ("theta1", "kw", "1", "Scalar | Fraction"),
                            ("theta2", "kw", "None", "Scalar | Fraction | None"),
                            ("ell1", "kw", "'1/8'", "Scalar | Fraction"), ("ell2", "kw", "'1/64'", "Scalar | Fraction"),
                            ("fields", "varkw", REQUIRED, "Any")), "Model"),
    (Enclosure, "as_dict"): ((), "dict[str, float]"),
    (Enclosure, "format"): ((("scale", "kw", "1", "Scalar"), ("places", "kw", "4", "int")), "str"),
    (ThresholdDifference, "format"): ((("places", "kw", "4", "int"),), "str"),
}

# (frozen, eq, order, unsafe_hash): identical for every public dataclass.
DATACLASS_OPTIONS = (True, True, False, False)

# Fields: (name, default, annotation). Model and Numerics are keyword-only
# (no __match_args__); in the other classes no field is keyword-only and
# __match_args__ follows the field order. TEXT marks a default made of
# human-readable text, which is not part of the API.
KEYWORD_ONLY = {"Model", "Numerics"}
TEXT = "<text>"
FACTORY = "<factory>"
DATACLASSES = {
    "Model": (("N", "24", "int"), ("lam", "'0.1'", "Scalar"), ("eta", "4", "int | Scalar"),
              ("convention", "'C-TX'", "Literal['C-TX', 'C-INR']"), ("m", "1", "int"), ("R0", "1", "Scalar"),
              ("d1", "'80/3'", "Scalar | Fraction"), ("d2", "160", "Scalar | Fraction"),
              ("g", "1", "Scalar | Fraction")),
    "Numerics": (("precision_bits", "160", "int"), ("ppp_dft_power", "18", "int"),
                 ("bank_policy", "'auto'", "Literal['auto', 'fresh']")),
    "SNRGrid": (("start", "-40", "Scalar"), ("stop", "96", "Scalar"), ("step", "'0.0625'", "Scalar")),
    "Contract": (("quantity", REQUIRED, "str"),
                 ("source", REQUIRED,
                  "Literal['provided-banks', 'mixed', 'analytic', 'provided-certificate', 'generated-banks']"),
                 ("precision_bits", REQUIRED, "int"), ("banks", "()", "tuple[tuple[str, str], ...]"),
                 ("interval_library", FACTORY, "str"), ("bank_precision_bits", "160", "int"),
                 ("assumptions", TEXT, "tuple[str, ...]"), ("notes", "()", "tuple[str, ...]"),
                 ("parameters", "()", "tuple[tuple[str, str], ...]")),
    "Enclosure": (("lower", REQUIRED, "float"), ("upper", REQUIRED, "float"), ("contract", REQUIRED, "Contract")),
    "SNRDecision": (("status", REQUIRED, "Status"), ("lower_db", REQUIRED, "float | None"),
                    ("upper_db", REQUIRED, "float | None"), ("floor", REQUIRED, "Enclosure"),
                    ("reason", REQUIRED, "str"), ("undecided_points", REQUIRED, "int | None"),
                    ("scope", REQUIRED, "str"), ("evaluation_contract", "None", "Contract | None"),
                    ("target", "None", "str | None")),
    "ComparisonRow": (("label", REQUIRED, "str"), ("floor", REQUIRED, "Enclosure"),
                      ("decision", REQUIRED, "SNRDecision"),
                      ("diagnostic", "None", "Literal['falsely feasible', 'masked'] | None")),
    "ThresholdDifference": (("lower", REQUIRED, "float"), ("upper", REQUIRED, "float")),
    "PreparedBank": (("logical", REQUIRED, "str"), ("stored_name", REQUIRED, "str | None"),
                     ("origin", REQUIRED, "Literal['embedded', 'cached', 'generated', 'fetched', 'missing']"),
                     ("sha256", REQUIRED, "str | None"), ("bytes", REQUIRED, "int | None"),
                     ("seconds", "0.0", "float"), ("estimated_seconds", "(0.0, 0.0)", "tuple[float, float] | None")),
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
# Keys of Contract.parameters, in order; largest_interferer_bound records interference="J_max".
PARAMETER_KEYS = ("N", "m", "lam", "eta", "R0", "convention", "user", "gain", "interference", "d1", "d2", "g")

KINDS = {inspect.Parameter.POSITIONAL_OR_KEYWORD: "pk", inspect.Parameter.KEYWORD_ONLY: "kw",
         inspect.Parameter.VAR_POSITIONAL: "var", inspect.Parameter.VAR_KEYWORD: "varkw",
         inspect.Parameter.POSITIONAL_ONLY: "po"}


def _signature(function):
    signature = inspect.signature(function)
    parameters = tuple(
        (name, KINDS[p.kind], REQUIRED if p.default is inspect.Parameter.empty else repr(p.default),
         None if p.annotation is inspect.Parameter.empty else p.annotation)
        for name, p in signature.parameters.items() if name != "self")
    returned = None if signature.return_annotation is inspect.Signature.empty else signature.return_annotation
    return parameters, returned


def test_public_names_are_exactly_recorded():
    assert set(certoutage.__all__) == set(FUNCTIONS) | set(DATACLASSES) | EXCEPTIONS | set(ALIASES)
    assert len(certoutage.__all__) == len(set(certoutage.__all__)) == 27
    for name in certoutage.__all__:
        assert hasattr(certoutage, name), name


@pytest.mark.parametrize("name", sorted(FUNCTIONS))
def test_function_signatures_are_recorded(name):
    function = getattr(certoutage, name)
    assert _signature(function) == FUNCTIONS[name]
    hints = typing.get_type_hints(function)          # every annotation resolves
    assert set(hints) == {p for p, *_ in FUNCTIONS[name][0]} | {"return"}


@pytest.mark.parametrize("owner, name", sorted(METHODS, key=lambda key: (key[0].__name__, key[1])))
def test_method_signatures_are_recorded(owner, name):
    assert _signature(getattr(owner, name)) == METHODS[(owner, name)]
    typing.get_type_hints(getattr(owner, name))


@pytest.mark.parametrize("name", sorted(DATACLASSES))
def test_dataclass_fields_and_options_are_recorded(name):
    cls = getattr(certoutage, name)
    assert dataclasses.is_dataclass(cls)
    p = cls.__dataclass_params__
    assert (p.frozen, p.eq, p.order, p.unsafe_hash) == DATACLASS_OPTIONS
    recorded = DATACLASSES[name]
    fields = dataclasses.fields(cls)
    assert len(fields) == len(recorded)
    keyword_only = name in KEYWORD_ONLY
    assert cls.__match_args__ == (() if keyword_only else tuple(f for f, *_ in recorded))
    for field in fields:
        assert field.kw_only is keyword_only, field.name
    observed = []
    for field, (_, default_record, _) in zip(fields, recorded):
        if field.default is not dataclasses.MISSING:
            default = TEXT if default_record == TEXT else repr(field.default)
        elif field.default_factory is not dataclasses.MISSING:
            default = FACTORY
        else:
            default = REQUIRED
        observed.append((field.name, default, field.type))
    assert tuple(observed) == recorded
    typing.get_type_hints(cls)


def test_decision_contract_is_a_property():
    assert isinstance(SNRDecision.__dict__["contract"], property)


def test_type_aliases_are_recorded():
    from certoutage import models
    for name, values in ALIASES.items():
        alias = getattr(certoutage, name)
        assert alias is getattr(models, name)
        assert typing.get_args(alias) == values, name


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


def test_contract_parameter_keys_are_recorded():
    floor = certoutage.floor(Model(), 1).contract.parameters
    assert tuple(key for key, _ in floor) == PARAMETER_KEYS
    assert dict(floor)["interference"] == "PPP" and dict(floor)["gain"] == "exact"
    largest = certoutage.largest_interferer_bound(Model(), 1).contract.parameters
    assert tuple(key for key, _ in largest) == PARAMETER_KEYS
    assert dict(largest)["interference"] == "J_max"
    assert all(isinstance(value, str) for _, value in floor + largest)


def test_exception_hierarchy():
    for cls in (IntegrityError, BankNotAvailable, BankDownloadError, CertificationError):
        assert issubclass(cls, CertoutageError)
    # The built-in bases of 0.4.0 are kept: existing handlers still catch.
    assert issubclass(IntegrityError, RuntimeError)
    assert issubclass(BankNotAvailable, LookupError)
    assert issubclass(BankDownloadError, BankNotAvailable)
    assert issubclass(CertificationError, ArithmeticError)
    assert not issubclass(IntegrityError, LookupError)
    assert not issubclass(BankNotAvailable, RuntimeError)
    assert CertoutageError.__bases__ == (Exception,)
    for name in EXCEPTIONS:
        cls = getattr(certoutage, name)
        error = pickle.loads(pickle.dumps(cls("message")))
        assert type(error) is cls and str(error) == "message"


def test_failed_internal_check_reaches_the_caller_as_certification_error(monkeypatch):
    from certoutage import _prepare, api

    def fail(*args, **kwargs):
        raise ZeroDivisionError("forced failure")

    monkeypatch.setattr(api, "_evaluate", fail)
    with pytest.raises(CertificationError, match="forced failure") as caught:
        certoutage.outage_enclosure(Model(), 1, 20)
    assert isinstance(caught.value, ArithmeticError) and isinstance(caught.value.__cause__, ZeroDivisionError)
    with pytest.raises(CertificationError):
        certoutage.required_snr(Model(), 1, "1e-3")
    monkeypatch.setattr(_prepare, "_plan", fail)
    with pytest.raises(CertificationError):
        certoutage.prepare(Model(), dry_run=True)
    with pytest.raises(CertificationError, match="Invalid probability enclosure"):
        Enclosure(0.5, 0.4, Contract("q", "analytic", 160))


_M = Model()
_E = Enclosure(0.1, 0.2, Contract("q", "analytic", 160))
_D = SNRDecision("feasible", 1.0, 2.0, _E, "r", 0, "s", None, "0.1")
_P = Contract("q", "analytic", 160, parameters=(("lam", "x"),))
_D_BAD_TARGET = SNRDecision("feasible", 1.0, 2.0, _E, "r", 0, "s", _E.contract, "abc")
_D_BAD_PARAMETER = SNRDecision("feasible", 1.0, 2.0, _E, "r", 0, "s", _P, "0.1")
_D_INVERTED = SNRDecision("feasible", 5.0, 2.0, _E, "r", 0, "s", None, "0.1")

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
    ("Model(convention=array)", lambda: Model(convention=np.array(["C-INR"])), ValueError),
    ("Model(d1=None)", lambda: Model(d1=None), ValueError),
    ("Model(d1='-inf')", lambda: Model(d1="-inf"), ValueError),
    ("Model(g='inf')", lambda: Model(g="inf"), ValueError),
    ("Model(R0=2)", lambda: Model(R0=2), ValueError),
    ("Model(foo=1)", lambda: Model(foo=1), TypeError),
    ("Model(24)", lambda: Model(24), TypeError),
    ("Numerics(192)", lambda: Numerics(192), TypeError),
    ("Model(N=np.True_)", lambda: Model(N=np.True_), ValueError),
    ("Model(m=np.True_)", lambda: Model(m=np.True_), ValueError),
    ("Model(lam=np.True_)", lambda: Model(lam=np.True_), ValueError),
    ("Model(d1=np.True_)", lambda: Model(d1=np.True_), ValueError),
    ("Model(N=np.float64(24.0))", lambda: Model(N=np.float64(24.0)), ValueError),
    ("Model(lam='1e-4001')", lambda: Model(lam="1e-4001"), ValueError),
    ("Numerics(precision_bits=np.True_)", lambda: Numerics(precision_bits=np.True_), ValueError),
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
    ("outage_enclosure(M, np.True_, 20)", lambda: certoutage.outage_enclosure(_M, np.True_, 20), ValueError),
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
    ("required_snr(grid=tuple)", lambda: certoutage.required_snr(_M, 1, "1e-3", grid=(0, 10, 1)), TypeError),
    ("required_snr(M, 1, t, SNRGrid())", lambda: certoutage.required_snr(_M, 1, "1e-3", certoutage.SNRGrid()),
     TypeError),
    ("compare_approximations(grid=None)",
     lambda: certoutage.compare_approximations(_M, 1, "1e-3", grid=None), TypeError),
    ("compare_approximations(M, 1, 2)", lambda: certoutage.compare_approximations(_M, 1, 2), ValueError),
    ("largest_interferer_bound(M, 0)", lambda: certoutage.largest_interferer_bound(_M, 0), ValueError),
    ("largest_interferer_bound(numerics=1)",
     lambda: certoutage.largest_interferer_bound(_M, 1, numerics=1), TypeError),
    ("threshold_difference(None, None)", lambda: threshold_difference(None, None), TypeError),
    ("threshold_difference(D, E)", lambda: threshold_difference(_D, _E), TypeError),
    ("threshold_difference(D, D) without parameters", lambda: threshold_difference(_D, _D), ValueError),
    ("threshold_difference, unreadable target", lambda: threshold_difference(_D_BAD_TARGET, _D_BAD_TARGET),
     ValueError),
    ("threshold_difference, unreadable parameter",
     lambda: threshold_difference(_D_BAD_PARAMETER, _D_BAD_PARAMETER), ValueError),
    ("threshold_difference, inverted bracket", lambda: threshold_difference(_D_INVERTED, _D), ValueError),
    ("Enclosure.format(scale=0)", lambda: _E.format(scale=0), ValueError),
    ("Enclosure.format(scale=True)", lambda: _E.format(scale=True), ValueError),
    ("Enclosure.format(places=True)", lambda: _E.format(places=True), ValueError),
    ("Enclosure.format(places=2.0)", lambda: _E.format(places=2.0), ValueError),
    ("ThresholdDifference.format(places=-1)", lambda: ThresholdDifference(0.0, 1.0).format(places=-1), ValueError),
    ("ThresholdDifference.format(2)", lambda: ThresholdDifference(0.0, 1.0).format(2), TypeError),
    ("Enclosure.format(places=np.True_)", lambda: _E.format(places=np.True_), ValueError),
    ("prepare(None)", lambda: certoutage.prepare(None), TypeError),
    ("prepare(gain='x')", lambda: certoutage.prepare(_M, gain="x"), ValueError),
    ("prepare(dry_run=1)", lambda: certoutage.prepare(_M, dry_run=1), TypeError),
    ("prepare(fetch='yes')", lambda: certoutage.prepare(_M, fetch="yes"), TypeError),
    ("prepare(Model(m=2), gain='chernoff')", lambda: certoutage.prepare(Model(m=2), gain="chernoff"), ValueError),
    ("fetch_banks()", lambda: certoutage.fetch_banks(), ValueError),
    ("fetch_banks(True)", lambda: certoutage.fetch_banks(True), ValueError),
    ("fetch_banks(np.True_)", lambda: certoutage.fetch_banks(np.True_), ValueError),
    ("fetch_banks(7)", lambda: certoutage.fetch_banks(7), ValueError),
    ("fetch_banks('8')", lambda: certoutage.fetch_banks("8"), ValueError),
    ("fetch_banks(8, timeout=0)", lambda: certoutage.fetch_banks(8, timeout=0), ValueError),
    ("fetch_banks(8, timeout=True)", lambda: certoutage.fetch_banks(8, timeout=True), ValueError),
    ("fetch_banks(8, url=..., directory=...)",
     lambda: certoutage.fetch_banks(8, url="https://example.org", directory="d"), ValueError),
    ("fetch_banks(8, url=5)", lambda: certoutage.fetch_banks(8, url=5), ValueError),
    ("fetch_banks(8, directory=5)", lambda: certoutage.fetch_banks(8, directory=5), ValueError),
    ("fetch_banks(8, url='ftp://...')", lambda: certoutage.fetch_banks(8, url="ftp://example.org/"),
     BankDownloadError),
    ("fetch_banks(8, directory=absent)",
     lambda: certoutage.fetch_banks(8, directory="/nonexistent-certoutage-directory"), BankDownloadError),
    ("fetch_banks(8, foo=1)", lambda: certoutage.fetch_banks(8, foo=1), TypeError),
    ("clear_cache(1)", lambda: certoutage.clear_cache(1), TypeError),
]


@pytest.mark.parametrize("call, expected", [(f, e) for _, f, e in REFUSALS], ids=[n for n, _, _ in REFUSALS])
def test_refusal_classes_follow_the_documented_rule(call, expected, monkeypatch):
    monkeypatch.delenv("CERTOUTAGE_OFFLINE", raising=False)    # the URL check comes first in any mode
    with pytest.raises(Exception) as caught:
        call()
    assert type(caught.value) is expected


def test_threshold_difference_refuses_other_objects_with_type_error():
    with pytest.raises(TypeError, match="SNRDecision"):
        threshold_difference(None, None)
    with pytest.raises(TypeError, match="SNRDecision"):
        threshold_difference(ThresholdDifference(0.0, 1.0), ThresholdDifference(0.0, 1.0))


@pytest.mark.parametrize("spelling", ["0.1", "0.10", "0.1000", 0.1, Decimal("0.100"), "1e-1", "1E-1"])
def test_lam_is_canonical(spelling):
    model = Model(lam=spelling)
    assert model == Model() and hash(model) == hash(Model()) and model.lam == "0.1"
    with localcontext() as context:
        context.prec = 1
        context.traps[Inexact] = context.traps[Rounded] = True
        assert Model(lam=spelling) == Model()


@pytest.mark.parametrize("spellings, canonical", [
    (("1", 1, 1.0, "1.00", "1E0"), "1"),
    (("10", 10, 10.0, "1e1", "1E+1", "10.000"), "10"),
    (("0", 0, 0.0, -0.0, "-0", "0.000", "0E+5"), "0"),
    (("0.5", "0.50", 0.5), "0.5"),
    (("1e-7", "0.0000001", "1.0E-7"), "1E-7"),
    (("0.30000000000000004",), "0.30000000000000004"),
    (("0.1000000000000000000000000001",), "0.1000000000000000000000000001"),
    (("1e-500", "1.000E-500"), "1E-500"),
])
def test_lam_spellings_give_one_model(spellings, canonical):
    models = [Model(lam=spelling) for spelling in spellings]
    assert {model.lam for model in models} == {canonical}
    assert len(set(models)) == 1


def test_lam_spelling_does_not_change_the_contract():
    assert certoutage.floor(Model(lam="0.10"), 1) == certoutage.floor(Model(), 1)
    assert (certoutage.largest_interferer_bound(Model(lam="1.00"), 1)
            == certoutage.largest_interferer_bound(Model(lam=1), 1))


@pytest.mark.parametrize("integer", [np.int64, np.int32, np.uint8, np.int16])
def test_numpy_integers_are_accepted_as_int(integer):
    model = Model(N=integer(24), m=integer(1), d2=integer(160), g=integer(1))
    assert model == Model() and hash(model) == hash(Model())
    assert type(model.N) is int and type(model.m) is int
    numerics = Numerics(precision_bits=integer(160), ppp_dft_power=integer(18))
    assert numerics == Numerics() and type(numerics.precision_bits) is int
    assert certoutage.floor(model, integer(1)) == certoutage.floor(Model(), 1)
    assert _E.format(places=integer(2)) == _E.format(places=2)
    assert ThresholdDifference(0.0, 1.0).format(places=integer(2)) == "[0.00, 1.00]"


def test_numpy_integer_sizes_reach_fetch_banks(monkeypatch, tmp_path):
    # The size check accepts numpy integers; the call then fails only on the
    # empty local directory, never on the size.
    with pytest.raises(BankDownloadError):
        certoutage.fetch_banks(np.int64(8), directory=tmp_path / "absent")
    with pytest.raises(ValueError, match="timeout"):
        certoutage.fetch_banks(np.int64(8), timeout=np.float64("nan"))

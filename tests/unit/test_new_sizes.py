"""Gain banks at sizes outside the archive, against references that do not
come from the package's inversion (PROOFS.md § 7)."""
import socket

import numpy as np
from flint import acb, arb
import pytest

from certoutage import _runtime as rt, clear_cache
from certoutage import _generate_gain as gen


def _refuse_network(*args, **kwargs):
    raise AssertionError("New-size tests attempted network access")


@pytest.fixture(autouse=True)
def isolated_store(monkeypatch, tmp_path):
    monkeypatch.setenv("CERTOUTAGE_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setattr(socket, "socket", _refuse_network)
    monkeypatch.setattr(socket, "create_connection", _refuse_network)
    clear_cache()
    yield
    clear_cache()


@pytest.mark.parametrize("N,m", [(9, 3), (13, 1), (63, 2)])
def test_new_size_grids_overlap(N, m):
    # At M = 2^10 the truncation remainder R_A is visible (Statement D3); at
    # M = 2^14 it is far smaller. Both certificates contain F_N, so they must
    # meet at every common node. A wrong remainder, period or alias at a new
    # size would separate them where the coarse grid is wide.
    coarse = gen.gain_arrays(N, m=m, power=10)
    fine = gen.gain_arrays(N, m=m, power=14)
    assert int(coarse["B"]) == int(fine["B"]) == gen.gain_period(N)
    step = 1 << 4
    lo = np.maximum(coarse["exact_lo"], fine["exact_lo"][::step])
    hi = np.minimum(coarse["exact_hi"], fine["exact_hi"][::step])
    assert np.all(lo <= hi)
    if (N, m) == (9, 3):
        # The coarse remainder is resolvable here, so the check is not vacuous.
        assert np.max(coarse["exact_hi"] - coarse["exact_lo"]) > 1e-5


def _transform_2f1(s, m):
    # Independent of _nakagami.integrals: Gradshteyn-Ryzhik 6.621.3,
    # int_0^inf a^(2m-1) e^(-sa) K_0(ba) da
    #   = sqrt(pi) Gamma(2m)^2 / Gamma(2m + 1/2) (s + b)^(-2m)
    #     2F1(2m, 1/2; 2m + 1/2; (s - b)/(s + b)),  b = 2m, Re s > -b.
    b = 2 * m
    C = 4 * arb(m) ** (2 * m) / arb.fac_ui(m - 1) ** 2
    mu = arb(2 * m)
    z = (s - b) / (s + b)
    pref = arb.pi().sqrt() * mu.gamma() ** 2 / (mu + arb(1) / 2).gamma()
    return C * pref * (s + b) ** (-2 * m) * z.hypgeom_2f1(mu, arb(1) / 2, mu + arb(1) / 2)


@pytest.mark.parametrize("N,m", [(13, 1), (63, 3)])
def test_new_size_independent_reference(N, m):
    # Reference F_N by a different inversion: period B' = 2B + 7, damping
    # c'B' = 34, direct trigonometric sum (no DFT, no half weight), transform
    # by 2F1. Rigorous enclosure, Arb aside: the omitted frequencies k > K
    # cost at most e^(c'x) (A/K)^N / (pi N) with A = (V_m + c')B'/(2 pi)
    # (Statement D2, with V_m from its closed form), and periodization leaves
    # F_N + a_0' - [0, a_0'] since probabilities are at most 1.
    power = 12
    with rt.arithmetic(200):
        bank = gen.gain_arrays(N, m=m, power=power, bits=160)
        B = gen.gain_period(N)
        Bp = 2 * B + 7
        cp = arb(34) / Bp
        V = 2 * m * (2 * m - 1) * (arb(m) - arb(1) / 2).gamma() ** 2 / arb.fac_ui(m - 1) ** 2
        A = (V + cp) * Bp / (2 * arb.pi())
        xmax = arb(B)
        # Smallest K with e^(c' B) (A/K)^N / (pi N) <= 1e-17.
        K = int(float((A * ((cp * xmax).exp() / (arb.pi() * N * arb('1e-17'))) ** (arb(1) / N)).upper())) + 1
        v = [_transform_2f1(acb(cp, 2 * arb.pi() * k / Bp), m) ** N / acb(cp, 2 * arb.pi() * k / Bp)
             for k in range(K + 1)]
        a0 = 1 / arb(34).expm1()
        M = 1 << power
        mid = (bank["exact_lo"] + bank["exact_hi"]) / 2
        nodes = sorted({int(np.searchsorted(mid, t)) for t in (1e-8, 1e-3, 0.3, 0.9, 1 - 1e-6)})
        checked = 0
        for j in nodes:
            if not 0 < j < M:
                continue
            x = arb(j) * B / M
            total = v[0].real
            for k in range(1, K + 1):
                total += 2 * (v[k] * acb(0, 2 * arb.pi() * k * x / Bp).exp()).real
            tail = (cp * x).exp() * (A / K) ** N / (arb.pi() * N)
            reference = ((cp * x).exp() * total / Bp - a0 + arb(0, tail.upper())
                         + arb(0).union(a0))
            certified = arb(bank["exact_lo"][j]).union(arb(bank["exact_hi"][j]))
            assert reference.rad() < arb('1e-14')
            assert reference.overlaps(certified), (N, m, j)
            checked += 1
        assert checked >= 4

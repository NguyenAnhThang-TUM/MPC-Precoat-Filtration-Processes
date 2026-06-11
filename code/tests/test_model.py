"""
Sanity / regression tests for the filtration simulator.

Run with:   pytest -q        (from the code/ directory)
or simply:  python tests/test_model.py
"""
from __future__ import annotations
import os
import sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from filtration import (
    FiltrationParameters, simulate_cycle, generate_measurements, SensorConfig,
    constant_concentration, step, constant_body_feed_ratio,
    alpha_blinding, simulate_consolidation, ConsolidationParameters,
)
from filtration.distributed_model import _solidosity_from_pressure


def test_blinding_law_limits():
    """alpha_bar -> alpha_p as beta->0, -> alpha_a as beta->inf, and is monotone."""
    p = FiltrationParameters()
    a_small = alpha_blinding(1e-4, 0.0, p)   # almost no aid
    a_large = alpha_blinding(1e4, 0.0, p)    # almost all aid
    assert abs(a_small - p.alpha_p0) / p.alpha_p0 < 0.05
    assert abs(a_large - p.alpha_a0) / p.alpha_a0 < 0.05
    # monotone decreasing in beta
    betas = np.linspace(0.05, 10, 40)
    vals = [alpha_blinding(b, 0.0, p) for b in betas]
    assert np.all(np.diff(vals) <= 1e-3 * p.alpha_p0)


def test_pressure_monotone_and_starts_at_medium():
    """dp rises monotonically and begins at the medium-only value mu*v*Rm0."""
    p = FiltrationParameters()
    cp = constant_concentration(p.cp_nominal)
    ca = constant_body_feed_ratio(0.8, cp)
    res = simulate_cycle(p, ca, cp, t_end=6000.0)
    v = p.Q / p.A
    dp0 = p.mu * v * p.Rm0
    assert abs(res.dp[0] - dp0) / dp0 < 1e-3
    assert np.all(np.diff(res.dp) >= -1.0)            # monotone (within tolerance)
    assert res.dp[-1] > res.dp[0]


def test_more_body_feed_extends_cycle():
    """Higher body-feed ratio (below the optimum) lengthens the cycle / filtrate."""
    p = FiltrationParameters()
    cp = constant_concentration(p.cp_nominal)
    res_lo = simulate_cycle(p, constant_body_feed_ratio(0.3, cp), cp, t_end=20000.0)
    res_hi = simulate_cycle(p, constant_body_feed_ratio(0.9, cp), cp, t_end=20000.0)
    assert res_hi.V[-1] > res_lo.V[-1]


def test_mass_balance():
    """Deposited masses equal concentration x filtrate volume per area."""
    p = FiltrationParameters()
    cp = constant_concentration(p.cp_nominal)
    ca = constant_body_feed_ratio(1.0, cp)
    res = simulate_cycle(p, ca, cp, t_end=4000.0, stop_at_dp_max=False)
    expected_mp = p.cp_nominal * res.V[-1] / p.A
    assert abs(res.m_p[-1] - expected_mp) / expected_mp < 1e-3


def test_measurements_shape_and_noise():
    """Synthetic measurements are produced on the sensor grid with finite noise."""
    p = FiltrationParameters()
    cp = step(p.cp_nominal, 1.5 * p.cp_nominal, 1500.0)
    ca = constant_body_feed_ratio(0.8, cp)
    res = simulate_cycle(p, ca, cp, t_end=6000.0)
    meas = generate_measurements(res, p, SensorConfig(seed=1))
    assert meas["dp_meas"].shape == meas["t"].shape
    assert np.all(np.isfinite(meas["dp_meas"]))
    # noisy != true but close
    assert not np.allclose(meas["dp_meas"], meas["dp_true"])
    assert np.std(meas["dp_meas"] - meas["dp_true"]) < 5e3


def test_consolidation_densifies_monotonically():
    """Nonlinear consolidation densifies from phi0 toward the loaded solidosity."""
    cp = ConsolidationParameters()
    res = simulate_consolidation(cp, p_s_load=4.0e5, t_end=600.0)
    phi_load = _solidosity_from_pressure(4.0e5, cp)
    mean_phi = res.phi.mean(axis=1)
    assert np.all(np.diff(mean_phi) >= -1e-9)              # monotone densification
    assert abs(res.phi[-1].mean() - phi_load) / phi_load < 0.02
    assert res.phi[-1, 0] >= res.phi[-1, -1] - 1e-9        # densest at septum


def _run_all():
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"PASS  {fn.__name__}")
    print(f"\n{len(fns)} tests passed.")


if __name__ == "__main__":
    _run_all()

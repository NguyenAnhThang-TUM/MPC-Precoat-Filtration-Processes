"""
Simulated data input for the precoat-filtration model.

Two roles:
  1. Build the *input schedules* that drive the simulation -- the manipulated
     body-feed dosing c_a(t) and the disturbance process-solids concentration
     c_p(t) (steps, ramps, constant ratios).
  2. Turn a high-fidelity simulation into a *synthetic measurement record*:
     sample the outputs at the sensor interval and corrupt them with realistic
     noise, producing the data an estimator/digital twin would actually receive.

All randomness is seeded for reproducibility.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable
import numpy as np

from .parameters import FiltrationParameters
from .lumped_model import SimulationResult

InputFn = Callable[[float], float]


# --------------------------------------------------------------------------- #
#  Input schedule builders
# --------------------------------------------------------------------------- #
def constant_concentration(value: float) -> InputFn:
    """A constant input/disturbance signal."""
    return lambda t: value


def step(value_before: float, value_after: float, t_step: float) -> InputFn:
    """A single step change at time t_step."""
    return lambda t: value_before if t < t_step else value_after


def ramp(value_before: float, value_after: float,
         t_start: float, t_end: float) -> InputFn:
    """A linear ramp between two levels over [t_start, t_end]."""
    def f(t: float) -> float:
        if t <= t_start:
            return value_before
        if t >= t_end:
            return value_after
        frac = (t - t_start) / (t_end - t_start)
        return value_before + frac * (value_after - value_before)
    return f


def constant_body_feed_ratio(beta: float, c_p_fn: InputFn) -> InputFn:
    """
    Body-feed dosing that holds a constant ratio beta = c_a/c_p against a
    (possibly time-varying) disturbance c_p(t).  This is the heuristic baseline
    policy the economic controller is meant to beat.
    """
    return lambda t: beta * c_p_fn(t)


# --------------------------------------------------------------------------- #
#  Synthetic measurement generation
# --------------------------------------------------------------------------- #
@dataclass
class SensorConfig:
    sample_dt: float = 30.0        # sensor sampling interval [s]
    dp_noise_std: float = 2.0e3    # pressure noise std [Pa]  (~0.4% of limit)
    q_noise_std: float = 2.0e-5    # flow noise std [m^3/s]
    tau_noise_std: float = 0.03    # turbidity noise std [NTU]
    dp_bias: float = 0.0           # optional constant pressure-sensor bias [Pa]
    seed: int = 0


def generate_measurements(
    result: SimulationResult,
    params: FiltrationParameters,
    sensors: SensorConfig | None = None,
) -> dict:
    """
    Resample a simulation onto the sensor grid and add Gaussian noise to the
    measured channels (dp, Q, turbidity). Returns a dict of arrays suitable for
    writing to CSV or feeding an estimator.

    The true (noise-free) states are also returned for validation / plotting.
    """
    sensors = sensors or SensorConfig()
    rng = np.random.default_rng(sensors.seed)

    t_end = float(result.t[-1])
    n = int(np.floor(t_end / sensors.sample_dt)) + 1
    t_s = np.arange(n) * sensors.sample_dt

    def interp(y):
        return np.interp(t_s, result.t, y)

    dp_true = interp(result.dp)
    tau_true = interp(result.tau)
    q_true = np.full_like(t_s, params.Q)

    dp_meas = dp_true + sensors.dp_bias + rng.normal(0.0, sensors.dp_noise_std, n)
    q_meas = q_true + rng.normal(0.0, sensors.q_noise_std, n)
    tau_meas = np.clip(tau_true + rng.normal(0.0, sensors.tau_noise_std, n), 0.0, None)

    return {
        "t": t_s,
        # measured (noisy) channels -- what the twin sees
        "dp_meas": dp_meas,
        "Q_meas": q_meas,
        "tau_meas": tau_meas,
        # ground truth -- for validation only (a real twin would not have these)
        "dp_true": dp_true,
        "tau_true": tau_true,
        "c_a": interp(result.c_a),
        "c_p": interp(result.c_p),
        "beta": interp(result.beta),
        "m_a": interp(result.m_a),
        "m_p": interp(result.m_p),
        "R_c": interp(result.R_c),
        "R_m": interp(result.R_m),
        "V": interp(result.V),
    }

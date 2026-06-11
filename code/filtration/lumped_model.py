"""
Lumped model M1 -- the control-oriented / virtual-plant simulator.

Constant-rate dead-end precoat filtration. State vector

    x = [ V, m_a, m_p, R_m, R_c ]

    V    cumulative filtrate volume                 [m^3]
    m_a  deposited aid mass per unit area           [kg/m^2]
    m_p  deposited process-solids mass per area      [kg/m^2]
    R_m  medium (septum) resistance                  [1/m]
    R_c  cake resistance                             [1/m]

Dynamics (constant superficial velocity v = Q/A), Eqs. (3.x), (4.x):

    dV/dt   = Q
    dm_a/dt = c_a(t) * v
    dm_p/dt = c_p(t) * v
    dR_m/dt = gamma_m * c_p(t) * v                       (slow medium blinding)
    dR_c/dt = alpha_bar(beta(t), dp) * (c_a + c_p) * v    (history-aware cake)

with the pressure output (resistance-in-series, Eq. 3.3)

    dp(t) = mu * v * (R_c + R_m).

The incremental cake form integrates the *instantaneous* specific resistance
against the mass deposited at that instant, so a layer laid down at a given
body-feed ratio keeps that resistance -- more faithful than applying one
alpha_bar to the whole cake, and it makes dp an explicit output (no implicit
algebraic solve).

The manipulated input is the body-feed dosing c_a(t); the measured disturbance
is the process-solids concentration c_p(t). Both are supplied as callables.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable
import numpy as np
from scipy.integrate import solve_ivp

from .parameters import FiltrationParameters
from .constitutive import alpha_blinding, filtrate_turbidity

InputFn = Callable[[float], float]


@dataclass
class SimulationResult:
    t: np.ndarray            # time [s]
    V: np.ndarray            # filtrate volume [m^3]
    m_a: np.ndarray          # aid mass/area [kg/m^2]
    m_p: np.ndarray          # solids mass/area [kg/m^2]
    R_m: np.ndarray          # medium resistance [1/m]
    R_c: np.ndarray          # cake resistance [1/m]
    dp: np.ndarray           # trans-cake pressure drop [Pa]
    tau: np.ndarray          # filtrate turbidity proxy [NTU]
    c_a: np.ndarray          # applied body-feed conc [kg/m^3]
    c_p: np.ndarray          # process-solids conc [kg/m^3]
    beta: np.ndarray         # body-feed ratio [-]
    terminated_at_limit: bool


def _pressure(R_c: float, R_m: float, v: float, p: FiltrationParameters) -> float:
    return p.mu * v * (R_c + R_m)


def simulate_cycle(
    params: FiltrationParameters,
    c_a_fn: InputFn,
    c_p_fn: InputFn,
    t_end: float = 7200.0,
    n_out: int = 481,
    R_c0: float = 0.0,
    stop_at_dp_max: bool = True,
) -> SimulationResult:
    """
    Simulate one filtration cycle (constant-rate) from a clean cake.

    Parameters
    ----------
    params   : FiltrationParameters
    c_a_fn   : callable t -> body-feed concentration c_a(t) [kg/m^3]  (the input)
    c_p_fn   : callable t -> process-solids concentration c_p(t) [kg/m^3] (disturbance)
    t_end    : maximum cycle duration [s]
    n_out    : number of output samples
    R_c0     : initial cake resistance [1/m]
    stop_at_dp_max : terminate the cycle when dp reaches the pressure limit

    Returns
    -------
    SimulationResult with all trajectories on a uniform time grid.
    """
    p = params
    v = p.Q / p.A  # superficial filtration velocity [m/s]

    def rhs(t, x):
        V, m_a, m_p, R_m, R_c = x
        c_a = max(c_a_fn(t), 0.0)
        c_p = max(c_p_fn(t), 1e-9)
        beta = c_a / c_p
        dp = _pressure(R_c, R_m, v, p)
        a_bar = alpha_blinding(beta, dp, p)
        return [
            p.Q,
            c_a * v,
            c_p * v,
            p.gamma_m * c_p * v,
            a_bar * (c_a + c_p) * v,
        ]

    # event: dp crosses the pressure limit
    def dp_limit_event(t, x):
        _, _, _, R_m, R_c = x
        return _pressure(R_c, R_m, v, p) - p.dp_max
    dp_limit_event.terminal = bool(stop_at_dp_max)
    dp_limit_event.direction = 1.0

    x0 = [0.0, 0.0, 0.0, p.Rm0, R_c0]
    t_eval = np.linspace(0.0, t_end, n_out)

    sol = solve_ivp(
        rhs, (0.0, t_end), x0, method="LSODA",
        t_eval=t_eval, events=dp_limit_event,
        rtol=1e-8, atol=1e-10, max_step=t_end / 50.0,
    )

    terminated = sol.t_events[0].size > 0
    t = sol.t
    V, m_a, m_p, R_m, R_c = sol.y

    dp = p.mu * v * (R_c + R_m)
    c_a = np.array([max(c_a_fn(ti), 0.0) for ti in t])
    c_p = np.array([max(c_p_fn(ti), 1e-9) for ti in t])
    beta = c_a / c_p
    m_tot = m_a + m_p
    tau = np.array([filtrate_turbidity(m_tot[i], dp[i], p) for i in range(t.size)])

    return SimulationResult(
        t=t, V=V, m_a=m_a, m_p=m_p, R_m=R_m, R_c=R_c, dp=dp, tau=tau,
        c_a=c_a, c_p=c_p, beta=beta, terminated_at_limit=terminated,
    )

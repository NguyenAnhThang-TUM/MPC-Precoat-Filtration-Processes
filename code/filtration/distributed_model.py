"""
Distributed model M2 -- illustrative nonlinear consolidation PDE solver.

This realises, numerically, the *diffusion mechanism* of the compressible-cake
PDE derived in Chapter 5: the local solidosity phi(x,t) evolves by a nonlinear
(degenerate) diffusion equation

    d phi / dt = d/dx [ D(phi) d phi / dx ],
    D(phi) = (k(phi) / mu) * (d p_s / d phi),                       (Eq. 5.6)

with power-law constitutive closures

    phi(p_s) = phi0 (1 + p_s/p_a)^beta_c   =>  p_s(phi) = p_a((phi/phi0)^(1/beta_c) - 1)
    k(phi)   = k0 (phi0/phi)^delta.                                 (Eq. 5.5)

SCOPE / HONESTY (see DISCLAIMER.md): this is the *fixed-domain consolidation
sub-problem* -- densification of an initially uniform cake under a load applied
at the septum boundary. It demonstrates the nonlinear-diffusion physics and the
near-septum dense layer, but it is NOT the full free-boundary filtration problem
(no moving cake surface, no Stefan growth, one-way driven). It is an illustrative
companion to the lumped virtual-plant model, which is the workhorse simulator.

Method of lines: cell-centred finite differences in x, stiff time integration by
SciPy's BDF. Boundary conditions: Dirichlet phi = phi_load at the septum (x=0,
driven by the applied solids pressure), zero-flux (Neumann) at the cake surface
(x=1).
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from scipy.integrate import solve_ivp


@dataclass
class ConsolidationParameters:
    phi0: float = 0.20      # reference / surface solidosity [-]
    p_a: float = 1.0e5      # constitutive scaling pressure [Pa]
    beta_c: float = 0.25    # compressibility exponent [-]
    delta: float = 2.5      # permeability exponent [-]
    k0: float = 1.0e-13     # reference permeability [m^2]
    mu: float = 1.0e-3      # filtrate viscosity [Pa s]
    L: float = 1.0e-2       # cake thickness for the sub-problem [m]


def _solidosity_from_pressure(p_s: float, p: ConsolidationParameters) -> float:
    return p.phi0 * (1.0 + p_s / p.p_a) ** p.beta_c


def _dps_dphi(phi: np.ndarray, p: ConsolidationParameters) -> np.ndarray:
    # p_s(phi) = p_a((phi/phi0)^(1/beta_c) - 1)  ->  derivative wrt phi
    return (p.p_a / (p.beta_c * p.phi0)) * (phi / p.phi0) ** (1.0 / p.beta_c - 1.0)


def _permeability(phi: np.ndarray, p: ConsolidationParameters) -> np.ndarray:
    return p.k0 * (p.phi0 / phi) ** p.delta


def _diffusivity(phi: np.ndarray, p: ConsolidationParameters) -> np.ndarray:
    return _permeability(phi, p) / p.mu * _dps_dphi(phi, p)


@dataclass
class ConsolidationResult:
    t: np.ndarray            # time [s]
    x: np.ndarray            # spatial nodes through the cake [m]
    phi: np.ndarray          # solidosity field, shape (n_t, n_x)


def simulate_consolidation(
    params: ConsolidationParameters | None = None,
    p_s_load: float = 4.0e5,
    t_end: float = 600.0,
    n_x: int = 41,
    n_out: int = 60,
) -> ConsolidationResult:
    """
    Solve the nonlinear consolidation diffusion under a step load p_s_load
    applied at the septum boundary (x=0), starting from a uniform cake phi0.

    Returns the solidosity field phi(x,t). Densification propagates from the
    septum inward; the steady state is phi = phi(p_s_load) throughout.
    """
    p = params or ConsolidationParameters()
    x = np.linspace(0.0, p.L, n_x)
    dx = x[1] - x[0]
    phi_load = _solidosity_from_pressure(p_s_load, p)
    phi_init = np.full(n_x, p.phi0)

    def rhs(t, phi):
        phi = np.clip(phi, p.phi0 * 0.5, phi_load * 1.5)
        # face diffusivities by harmonic mean (series resistances)
        Df = 2.0 * _diffusivity(phi[:-1], p) * _diffusivity(phi[1:], p) / (
            _diffusivity(phi[:-1], p) + _diffusivity(phi[1:], p))
        flux = Df * np.diff(phi) / dx              # at interior faces
        dphidt = np.zeros_like(phi)
        dphidt[1:-1] = (flux[1:] - flux[:-1]) / dx
        # x=0 septum: Dirichlet phi = phi_load  -> hold (rate 0, set in IC/clip)
        dphidt[0] = 0.0
        # x=L surface: zero-flux Neumann -> mirror
        dphidt[-1] = (-flux[-1]) / dx
        return dphidt

    phi_init[0] = phi_load  # impose Dirichlet load at the septum from t=0+
    t_eval = np.linspace(0.0, t_end, n_out)
    sol = solve_ivp(rhs, (0.0, t_end), phi_init, method="BDF",
                    t_eval=t_eval, rtol=1e-6, atol=1e-9)

    return ConsolidationResult(t=sol.t, x=x, phi=sol.y.T)

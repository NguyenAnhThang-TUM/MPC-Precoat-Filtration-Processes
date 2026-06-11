"""
Model parameters for the precoat-filtration digital-twin simulator.

The default values reproduce the *illustrative* parameter set of the monograph
(Appendix E, Tables E.1-E.3). They are physically plausible order-of-magnitude
values chosen to exercise the framework -- NOT calibrated to a real filter.
See DISCLAIMER.md.

Symbol map (thesis -> code):
    A          filtration area                         [m^2]
    mu         filtrate dynamic viscosity              [Pa s]
    Q          nominal volumetric flow (constant-rate) [m^3/s]
    dp_max     hydraulic / pump pressure limit         [Pa]
    cp         nominal process-solids concentration    [kg/m^3]
    alpha_a0   aid reference specific resistance        [m/kg]
    alpha_p0   process-solids reference resistance      [m/kg]
    n_a, n_p   compressibility indices (aid / solids)   [-]
    p_a        constitutive scaling pressure            [Pa]
    eta        blinding synergy parameter               [-]
    r          density ratio rho_a / rho_p              [-]
    Rm0        initial medium (septum) resistance       [1/m]
    gamma_m    medium-ageing rate                       [1/kg]
    rho_s      solids density                           [kg/m^3]
"""
from __future__ import annotations
from dataclasses import dataclass, asdict


@dataclass
class FiltrationParameters:
    # --- geometry / operating ---
    A: float = 10.0
    mu: float = 1.0e-3
    Q: float = 5.0e-3
    dp_max: float = 5.0e5
    cp_nominal: float = 0.5
    # --- constitutive (blinding law + compressibility) ---
    alpha_a0: float = 1.0e11
    alpha_p0: float = 5.0e12
    n_a: float = 0.10
    n_p: float = 0.60
    p_a: float = 1.0e5
    eta: float = 0.60
    r: float = 1.0
    Rm0: float = 1.0e11
    gamma_m: float = 1.0e9
    rho_s: float = 2200.0
    # --- quality (turbidity / breakthrough) model, Eq. (3.18) ---
    tau0: float = 5.0          # NTU-proxy, fresh-cake breakthrough level
    theta1: float = 5.0        # capture establishment per (kg/m^2) deposited
    theta2: float = 2.0e-6     # stress-induced breakthrough coeff [1/Pa]
    p_crit_frac: float = 0.85  # critical pressure as fraction of dp_max
    tau_max: float = 1.0       # product quality limit [NTU-proxy]
    # --- economics (relative prices), Eq. (8.x) ---
    pi_a: float = 1.0          # filter-aid price
    pi_e: float = 0.3          # energy price
    pi_w: float = 0.5          # waste / cleaning price

    @property
    def p_crit(self) -> float:
        """Critical pressure for stress-induced breakthrough [Pa]."""
        return self.p_crit_frac * self.dp_max

    def to_dict(self) -> dict:
        return asdict(self)

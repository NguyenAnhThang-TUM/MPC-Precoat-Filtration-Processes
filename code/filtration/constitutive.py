"""
Constitutive relations for precoat filtration.

Implements:
  * pressure-dependent pure-component specific resistances (Eq. 3.10 / 4.x),
  * the harmonic-blend body-feed *blinding law* for the composite specific
    resistance (Eq. 4.2), the central modelling object of the thesis,
  * the filtrate-quality (turbidity / breakthrough) model (Eq. 3.18).

NOTE (see DISCLAIMER.md): the blinding law is an original, *unvalidated*
construction. It satisfies the correct limits and monotonicity but has not been
fitted to data.
"""
from __future__ import annotations
import numpy as np
from .parameters import FiltrationParameters


def alpha_aid(dp: float, p: FiltrationParameters) -> float:
    """Pure filter-aid specific resistance alpha_a(dp) [m/kg]. Eq. (3.10)."""
    return p.alpha_a0 * (1.0 + dp / p.p_a) ** p.n_a


def alpha_solids(dp: float, p: FiltrationParameters) -> float:
    """Pure process-solids specific resistance alpha_p(dp) [m/kg]. Eq. (3.10)."""
    return p.alpha_p0 * (1.0 + dp / p.p_a) ** p.n_p


def aid_volume_fraction(beta: float, p: FiltrationParameters) -> float:
    """
    Volumetric aid fraction of the deposited solids, phi_a = beta / (beta + r),
    with beta = c_a / c_p the body-feed ratio and r = rho_a / rho_p. Eq. (4.x).
    """
    beta = max(beta, 0.0)
    return beta / (beta + p.r)


def alpha_blinding(beta: float, dp: float, p: FiltrationParameters) -> float:
    """
    Harmonic-blend blinding law for the composite specific resistance
    alpha_bar(beta, dp) [m/kg].  Eq. (4.2):

        1/alpha_bar = phi_a/alpha_a + (1-phi_a)/alpha_p * (1 - eta phi_a (1-phi_a))^{-1}

    Limits: beta -> inf  => alpha_bar -> alpha_a (pure aid, low resistance)
            beta -> 0    => alpha_bar -> alpha_p (process solids, high resistance)
    The synergy term (eta) deepens the resistance reduction at intermediate beta.
    """
    phi_a = aid_volume_fraction(beta, p)
    a_a = alpha_aid(dp, p)
    a_p = alpha_solids(dp, p)
    synergy = 1.0 - p.eta * phi_a * (1.0 - phi_a)
    synergy = max(synergy, 1.0e-6)  # guard (eta < 1 keeps this positive anyway)
    inv = phi_a / a_a + (1.0 - phi_a) / a_p / synergy
    return 1.0 / inv


def filtrate_turbidity(m_total: float, dp: float, p: FiltrationParameters) -> float:
    """
    Filtrate turbidity / breakthrough proxy tau, Eq. (3.18):

        tau = tau0 * exp(-theta1 * m) + theta2 * max(dp - p_crit, 0)

    Decreases as the cake matures (deposited mass m grows) and rises under
    hydraulic stress above the critical pressure.
    """
    establishment = p.tau0 * np.exp(-p.theta1 * m_total)
    breakthrough = p.theta2 * max(dp - p.p_crit, 0.0)
    return establishment + breakthrough

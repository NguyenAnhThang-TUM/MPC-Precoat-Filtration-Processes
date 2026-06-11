"""
filtration -- a NumPy/SciPy simulator for body-feed precoat filtration.

Companion code to the monograph "Digital Twin and Model Predictive Control for
Precoat Filtration". Implements the constitutive blinding law, the lumped
virtual-plant model M1, an illustrative distributed consolidation PDE solver
(M2), and synthetic measurement generation.

See DISCLAIMER.md: illustrative, unvalidated, not calibrated to real data.
"""
from .parameters import FiltrationParameters
from .constitutive import (
    alpha_aid, alpha_solids, alpha_blinding,
    aid_volume_fraction, filtrate_turbidity,
)
from .lumped_model import simulate_cycle, SimulationResult
from .distributed_model import (
    simulate_consolidation, ConsolidationParameters, ConsolidationResult,
)
from .data_generation import (
    SensorConfig, generate_measurements,
    constant_concentration, step, ramp, constant_body_feed_ratio,
)

__all__ = [
    "FiltrationParameters",
    "alpha_aid", "alpha_solids", "alpha_blinding",
    "aid_volume_fraction", "filtrate_turbidity",
    "simulate_cycle", "SimulationResult",
    "simulate_consolidation", "ConsolidationParameters", "ConsolidationResult",
    "SensorConfig", "generate_measurements",
    "constant_concentration", "step", "ramp", "constant_body_feed_ratio",
]
__version__ = "1.0.0"

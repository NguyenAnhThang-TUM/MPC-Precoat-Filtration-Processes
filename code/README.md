# `filtration` — precoat-filtration model simulator (Python)

A small, dependency-light (NumPy/SciPy) reference implementation of the models in the
monograph. It simulates body-feed precoat filtration and generates **synthetic noisy sensor
data** — the "virtual plant + measurement" setup the thesis uses to drive a digital twin.

> ⚠️ **Illustrative and unvalidated.** Parameters are plausible order-of-magnitude values, not
> calibrated to a real filter; the body-feed *blinding law* is an original, unproven construction.
> See [`../DISCLAIMER.md`](../DISCLAIMER.md). Do not treat outputs as measured results.

## What it implements

| Module | Contents | Thesis ref. |
|---|---|---|
| `parameters.py` | `FiltrationParameters` dataclass (geometry, constitutive, quality, economics) | Appendix E |
| `constitutive.py` | compressibility laws, **harmonic-blend blinding law** `alpha_bar(beta, dp)`, quality model | Eq. (3.10), (4.2), (3.18) |
| `lumped_model.py` | **M1** constant-rate virtual-plant simulator (history-aware cake resistance) | Ch. 3–4 |
| `distributed_model.py` | **M2** illustrative nonlinear *consolidation* PDE (method of lines) | Ch. 5, Eq. (5.6) |
| `data_generation.py` | input schedules (step/ramp/constant-ratio) + synthetic noisy measurements | Ch. 8/10 |

## Install & run

```bash
cd code
pip install -r requirements.txt

# end-to-end demo: simulate a cycle with a feed disturbance, write CSV + plots
python scripts/simulate_demo.py --outdir outputs

# run the sanity tests
python tests/test_model.py        # or:  pytest -q
```

The demo writes `outputs/synthetic_measurements.csv` (the noisy sensor record a digital twin would
consume) and `outputs/simulation_demo.png` (pressure trajectory, inputs, and synthetic pressure /
quality sensors).

## Minimal example

```python
from filtration import (FiltrationParameters, simulate_cycle,
                        constant_concentration, constant_body_feed_ratio,
                        generate_measurements, SensorConfig)

p   = FiltrationParameters()
cp  = constant_concentration(p.cp_nominal)        # process-solids feed [kg/m^3]
ca  = constant_body_feed_ratio(0.8, cp)           # hold body-feed ratio beta = 0.8
res = simulate_cycle(p, ca, cp)                   # constant-rate cycle to dp_max

meas = generate_measurements(res, p, SensorConfig(seed=0))   # noisy synthetic data
print(meas["dp_meas"][:5])                                   # pressure samples [Pa]
```

## Model summary

Constant-rate dead-end filtration with superficial velocity `v = Q/A`. State
`x = [V, m_a, m_p, R_m, R_c]`; pressure output `dp = mu*v*(R_c + R_m)`. The cake resistance is
built incrementally,

```
dR_c/dt = alpha_bar(beta, dp) * (c_a + c_p) * v ,   beta = c_a / c_p,
```

so each deposited layer keeps the specific resistance prevailing when it formed. The blinding law
`alpha_bar` interpolates between the (low) pure-aid resistance and the (high) process-solids
resistance, so more body feed lowers the resistance per unit filtrate — up to an optimum, beyond
which the extra deposited aid mass dominates.

## Not implemented (documented next steps)

- The **full free-boundary filtration PDE** with moving cake surface and Stefan growth (Ch. 5):
  `distributed_model.py` solves only the fixed-domain consolidation sub-problem.
- The **MHE digital twin** and **economic MPC** (Ch. 7–9). The synthetic measurements here are
  exactly the input such an estimator would consume; a CasADi/`do-mpc` implementation is the
  natural next addition (see `../CONTRIBUTING.md`).

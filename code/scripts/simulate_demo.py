#!/usr/bin/env python3
"""
End-to-end demonstration of the precoat-filtration simulator.

Scenario (illustrative): a constant-rate cycle in which the process-solids feed
concentration c_p steps up partway through the cycle (a feed disturbance). Two
body-feed dosing policies are compared:

  * baseline   -- hold a constant body-feed ratio beta (current practice);
  * anticipatory -- raise beta after the disturbance (what an economic
    controller would do) to hold the cake resistance down.

The script then generates a synthetic *noisy measurement record* from the
baseline cycle (the data a digital twin / estimator would receive), writes it to
CSV, and saves summary plots.

Usage:
    python scripts/simulate_demo.py [--outdir DIR] [--seed N]

All numbers are illustrative; see DISCLAIMER.md.
"""
from __future__ import annotations
import argparse
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# allow running from repo root or from code/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from filtration import (
    FiltrationParameters, simulate_cycle, generate_measurements, SensorConfig,
    step, constant_body_feed_ratio,
)


def main() -> None:
    ap = argparse.ArgumentParser(description="Precoat-filtration simulation demo")
    ap.add_argument("--outdir", default=".", help="output directory")
    ap.add_argument("--seed", type=int, default=0, help="measurement-noise seed")
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    p = FiltrationParameters()

    # ---- disturbance: process-solids concentration steps up at t = 2400 s ----
    t_dist = 2400.0
    c_p_fn = step(p.cp_nominal, 1.6 * p.cp_nominal, t_dist)

    # Two operating points, each holding a constant body-feed ratio against the
    # same feed disturbance. They illustrate the body-feed effect (more aid ->
    # lower resistance per unit filtrate -> longer cycle) and the model's
    # response to a disturbance. They are NOT a controller comparison.
    beta_low, beta_high = 0.4, 0.9
    c_a_low = constant_body_feed_ratio(beta_low, c_p_fn)
    c_a_high = constant_body_feed_ratio(beta_high, c_p_fn)

    sim_low = simulate_cycle(p, c_a_low, c_p_fn, t_end=12000.0)
    sim_high = simulate_cycle(p, c_a_high, c_p_fn, t_end=12000.0)

    # ---- synthetic measurements from the higher-body-feed cycle ----
    sensors = SensorConfig(seed=args.seed)
    meas = generate_measurements(sim_high, p, sensors)

    # ---- write CSV ----
    csv_path = os.path.join(args.outdir, "synthetic_measurements.csv")
    cols = ["t", "dp_meas", "Q_meas", "tau_meas",
            "dp_true", "tau_true", "c_a", "c_p", "beta",
            "m_a", "m_p", "R_c", "R_m", "V"]
    header = ",".join(cols)
    data = np.column_stack([meas[c] for c in cols])
    np.savetxt(csv_path, data, delimiter=",", header=header, comments="",
               fmt="%.6e")

    # ---- console summary ----
    def cycle_minutes(sim):
        return sim.t[-1] / 60.0 if sim.terminated_at_limit else float("nan")

    print("Precoat-filtration simulation demo (illustrative)")
    print("-" * 52)
    print(f"low  body feed (beta={beta_low:.1f}): "
          f"cycle {cycle_minutes(sim_low):5.1f} min, "
          f"final dp {sim_low.dp[-1]/1e5:4.2f} bar, "
          f"filtrate {sim_low.V[-1]:6.2f} m^3")
    print(f"high body feed (beta={beta_high:.1f}): "
          f"cycle {cycle_minutes(sim_high):5.1f} min, "
          f"final dp {sim_high.dp[-1]/1e5:4.2f} bar, "
          f"filtrate {sim_high.V[-1]:6.2f} m^3")
    print(f"\nwrote {meas['t'].size} synthetic samples -> {csv_path}")

    # ---- plots ----
    fig, ax = plt.subplots(2, 2, figsize=(11, 7))

    ax[0, 0].plot(sim_low.t / 60, sim_low.dp / 1e5, label=f"low body feed (beta={beta_low:.1f})")
    ax[0, 0].plot(sim_high.t / 60, sim_high.dp / 1e5, "--", label=f"high body feed (beta={beta_high:.1f})")
    ax[0, 0].axhline(p.dp_max / 1e5, color="k", ls=":", lw=1, label="dp_max")
    ax[0, 0].axvline(t_dist / 60, color="gray", ls="--", lw=0.8)
    ax[0, 0].set_xlabel("time [min]"); ax[0, 0].set_ylabel("trans-cake dp [bar]")
    ax[0, 0].set_title("Pressure trajectory"); ax[0, 0].legend(fontsize=8)
    ax[0, 0].grid(alpha=0.3)

    ax[0, 1].plot(sim_low.t / 60, sim_low.c_p, color="tab:red", label="c_p (disturbance)")
    ax[0, 1].plot(sim_low.t / 60, sim_low.c_a, label=f"c_a, beta={beta_low:.1f}")
    ax[0, 1].plot(sim_high.t / 60, sim_high.c_a, "--", label=f"c_a, beta={beta_high:.1f}")
    ax[0, 1].axvline(t_dist / 60, color="gray", ls="--", lw=0.8)
    ax[0, 1].set_xlabel("time [min]"); ax[0, 1].set_ylabel("concentration [kg/m$^3$]")
    ax[0, 1].set_title("Inputs: body-feed dosing & disturbance"); ax[0, 1].legend(fontsize=8)
    ax[0, 1].grid(alpha=0.3)

    ax[1, 0].plot(meas["t"] / 60, meas["dp_meas"] / 1e5, ".", ms=3,
                  alpha=0.6, label="noisy measurement")
    ax[1, 0].plot(meas["t"] / 60, meas["dp_true"] / 1e5, "-", lw=1.2, label="ground truth")
    ax[1, 0].set_xlabel("time [min]"); ax[1, 0].set_ylabel("dp [bar]")
    ax[1, 0].set_title("Synthetic pressure sensor")
    ax[1, 0].legend(fontsize=8); ax[1, 0].grid(alpha=0.3)

    ax[1, 1].plot(meas["t"] / 60, meas["tau_meas"], ".", ms=3, alpha=0.6,
                  label="noisy turbidity")
    ax[1, 1].plot(meas["t"] / 60, meas["tau_true"], "-", lw=1.2, label="ground truth")
    ax[1, 1].axhline(p.tau_max, color="k", ls=":", lw=1, label="tau_max")
    ax[1, 1].set_xlabel("time [min]"); ax[1, 1].set_ylabel("turbidity [NTU-proxy]")
    ax[1, 1].set_title("Synthetic quality sensor")
    ax[1, 1].legend(fontsize=8); ax[1, 1].grid(alpha=0.3)

    fig.suptitle("Precoat filtration -- illustrative simulation & synthetic data",
                 fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    png_path = os.path.join(args.outdir, "simulation_demo.png")
    fig.savefig(png_path, dpi=130)
    print(f"wrote plots -> {png_path}")


if __name__ == "__main__":
    main()

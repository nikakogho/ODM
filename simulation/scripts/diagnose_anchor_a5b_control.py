"""Print a compact A5B seat-proof control trace for controller tuning."""

from __future__ import annotations

import math
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from odm_sim.anchor_a5b_continuous_capture_3d import load_scenario, simulate_case


def main() -> None:
    scenario = load_scenario(ROOT / "scenarios" / "anchor_a5b_continuous_capture_proof_3d.json")
    result = simulate_case(scenario, scenario.cases[0])
    print("time  target tension  dT/dt  command surface payout  body_v projectile_v current")
    for index, row in enumerate(result.samples):
        if row["time_s"] < 2.0 or index % 125:
            continue
        side = row["left"]
        body_v = math.sqrt(sum(value * value for value in row["body_com_velocity_m_per_s"]))
        projectile_v = math.sqrt(sum(value * value for value in side["velocity_m_per_s"]))
        print(
            f"{row['time_s']:4.2f} {side['target_tension_n']:6.1f} {side['tension_n']:7.1f} "
            f"{side['sampled_tension_rate_n_per_s']:7.1f} {side['command_retrieval_speed_m_per_s']:7.4f} "
            f"{side['axis_surface_speed_m_per_s']:7.4f} {side['payout_speed_m_per_s']:7.4f} "
            f"{body_v:7.4f} {projectile_v:7.4f} {side['phase_current_a']:6.2f}"
        )
    print(result.summary)


if __name__ == "__main__":
    main()

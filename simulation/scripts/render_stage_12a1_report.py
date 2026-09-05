"""Static scientific figures from saved evidence only; no physics recomputed."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/stage_12a1/shared_timeline_reference"


def read(name): return json.loads((OUT/name).read_text(encoding="utf-8"))


def main():
    history = read("reference_time_history.json")
    restart = read("restart_boundaries.json")
    audit = read("summary.json")["audit"]
    energy = read("energy_boundary_diagnostic.json")
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": .16})
    blue, orange, green = "#17628b", "#cc6a1d", "#187d5c"
    t = [r["elapsed_i2_2c_s"] for r in history]
    checkpoints = [r["elapsed_s"] for r in restart]
    fig, axes = plt.subplots(2, 2, figsize=(12, 7), layout="constrained")
    fig.suptitle("Stage 12A-1: the supported simulation survives save / reload", fontsize=16)
    ax = axes[0,0]
    ax.plot(t, [r["rise_m"] for r in history], color=blue, label="Reference and resumed run: exact overlap")
    ax.axhline(.5, color="#777777", ls="--", lw=1, label="Requested rise: 0.5 m")
    initial_y = restart[0]["before"]["com_m"][1]
    ax.scatter(checkpoints, [r["after"]["com_m"][1]-initial_y for r in restart], marker="o", s=28, color=orange, zorder=4, label="JSON restart boundaries")
    ax.set(title="Motion is continuous", ylabel="Rise (m)")
    ax.legend(fontsize=8, loc="upper left")
    ax.annotate("60.64 mm overshoot\nremains an open control issue", xy=(6.54, .56064), xytext=(6.8,.22), arrowprops={"arrowstyle":"->", "color":"#555555"}, fontsize=9)
    ax = axes[0,1]
    for side, color, style in (("left",blue,"-"),("right",orange,"--")):
        origin = history[0][side+"_paid_length_m"]
        ax.plot(t, [origin-r[side+"_paid_length_m"] for r in history], style, color=color, label=side.title())
    ax.set(title="Neither line resets", ylabel="Cable retrieved since start (m)")
    ax.legend()
    ax = axes[1,0]
    ax.plot(t, [100*r["battery_soc"] for r in history], color=green)
    ax.scatter(checkpoints, [100*r["after"]["battery_soc"] for r in restart], s=25, color=orange, zorder=4)
    ax.set(title="Battery use carries across every restart", ylabel="Battery charge (%)")
    ax.ticklabel_format(axis="y", useOffset=False)
    ax = axes[1,1]
    for key,label,color,style in (("motor_temperature_deg_c","Left motor",blue,"-"),("esc_temperature_deg_c","Left controller",orange,"--")):
        ax.plot(checkpoints, [r["after"][key]["left"] for r in restart], style, marker="o", ms=4, color=color, label=label)
    ax.set(title="Heat is retained too (values at restart times)", ylabel="Temperature (degrees C)")
    ax.legend()
    for ax in axes.flat:
        ax.set_xlabel("Time since supported-motion start (s)")
        ax.set_xlim(0,10.48)
    fig.text(.5, -.012, "Simulation-only reference. Starts already attached and wall-supported; new cable/contact/environment/supervisor feedback is not yet enabled.", ha="center", fontsize=9)
    fig.savefig(OUT/"restart-continuity.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), layout="constrained")
    fig.suptitle("An inherited fault-ledger error — not a changed trajectory", fontsize=16)
    coarse = energy["rows"][0]["samples"]
    axes[0].plot([r["elapsed_s"] for r in coarse], [r["inherited_residual_j"] for r in coarse], label="Inherited residual", color=orange)
    axes[0].plot([r["elapsed_s"] for r in coarse], [r["body_volume_residual_j"] for r in coarse], label="Consistent body + cable boundary", color=blue)
    axes[0].axvline(2.5, color="#777777", ls="--", lw=1)
    axes[0].set(title="Power-loss case at 2.5 s", xlabel="Time since supported-motion start (s)", ylabel="Signed energy discrepancy (J)")
    axes[0].legend(fontsize=9)
    dts = [r["dt_s"]*1000 for r in energy["rows"]]
    axes[1].plot(dts, [r["maximum_body_volume_residual_j"] for r in energy["rows"]], "o-", color=blue)
    axes[1].set(title="Remaining discrepancy does not vanish", xlabel="Physics timestep (ms)", ylabel="Maximum consistent-boundary discrepancy (J)", ylim=(0,.02))
    axes[1].invert_xaxis()
    axes[1].annotate("~0.017 J remains; further accounting\nand coupling checks are required", xy=(.5,.009), ha="center", fontsize=9)
    fig.savefig(OUT/"energy-boundary-diagnosis.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    names = ("reference_time_history.json", "restart_boundaries.json", "summary.json", "energy_boundary_diagnostic.json")
    manifest = {"source_sha256": {name: hashlib.sha256((OUT/name).read_bytes()).hexdigest() for name in names},
                "renderer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "figures": ["restart-continuity.png", "energy-boundary-diagnosis.png"],
                "physics_recomputed": False, "saved_trace_values_compared": audit["sealed_trace_comparison"]["numeric_values_compared"]}
    (OUT/"figure-source-manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__": main()

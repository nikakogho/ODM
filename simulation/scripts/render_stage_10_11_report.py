"""Render scientific figures directly from sealed result files; no physics run."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import NullLocator

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/stage_10_11_review"
SOURCES = {}
PATHS = {
    "10a": ROOT / "results/stage_10a/candidate_distributed_flexible_cable_benchmarks",
    "10b": ROOT / "results/stage_10b/candidate_guided_capstan_storage_reintegration",
    "a6": ROOT / "results/stage_a6/candidate_detailed_attachment_uncertainty",
    "11a": ROOT / "results/stage_11a/candidate_environment_structure_contacts",
    "11b": ROOT / "results/stage_11b/candidate_sensing_fault_supervision",
}


def read(stage, filename):
    path = PATHS[stage] / filename
    SOURCES[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "medium", "axes.labelcolor": "#27323a", "text.color": "#27323a", "axes.edgecolor": "#bac2c8", "xtick.color": "#45535d", "ytick.color": "#45535d", "grid.alpha": .2})
    blue, amber, red = "#236c91", "#aa6a13", "#a73a36"
    fig, axes = plt.subplots(3, 2, figsize=(14, 12), layout="constrained")
    fig.suptitle("Stage 10–11: what the simulations actually show", fontsize=20, x=.04, ha="left")
    wave = read("10a", "visualization_data.json")["axial_mesh"]
    ax = axes[0, 0]
    ax.loglog([r["segments"] for r in wave], [r["relative_error"] * 100 for r in wave], "o-", color=blue)
    ax.set(title="10A · More cable segments reduce wave error", xlabel="Cable segments", ylabel="Frequency error versus analytic solution (%)")
    ax.set_xticks([16, 32, 64, 128], labels=[16, 32, 64, 128]); ax.xaxis.set_minor_locator(NullLocator()); ax.grid(True, which="both")
    ax.annotate(f"{wave[-1]['relative_error'] * 100:.4f}% at 128", (128, wave[-1]["relative_error"] * 100), xytext=(-10, 14), textcoords="offset points", ha="right")

    slack = read("10b", "slack_pickup_time_history.json")
    slack_reference = read("10b", "summary.json")["audit"]["slack_pickup"]["reduced_final_tension_n"]
    ax = axes[0, 1]
    ax.plot([r["time_s"] * 1000 for r in slack], [r["maximum_segment_tension_n"] for r in slack], color=blue, label="Largest segment tension")
    ax.axhline(slack_reference, color=amber, linestyle="--", label="Final static reference")
    ax.set(title="10B · Taking up slack causes a load spike", xlabel="Time after pickup starts (ms)", ylabel="Tension (N)")
    ax.legend(loc="lower right", fontsize=10); ax.grid(True)

    impact = read("a6", "contact_time_history.json")
    ax = axes[1, 0]
    ax.plot([r["time_s"] * 1000 for r in impact], [r["force_n"] / 1000 for r in impact], color=blue)
    ax.set(title="A6 · Target contact produces a short force pulse", xlabel="Time after contact (ms)", ylabel="Normal contact force (kN)")
    ax.grid(True)
    peak = max(impact, key=lambda row: row["force_n"])
    ax.annotate(f"{peak['force_n']/1000:.2f} kN", (peak["time_s"] * 1000, peak["force_n"] / 1000), xytext=(12, -5), textcoords="offset points")

    env = read("11a", "summary.json")["audit"]["environment_cases"]
    ax = axes[1, 1]
    keys = ["still_air_20c", "crosswind_plus_12mps_20c", "crosswind_gust_18mps_20c", "crosswind_plus_12mps_cold", "crosswind_plus_12mps_hot"]
    labels = ["Still air", "12 m/s", "18 m/s gust", "12 m/s, −20°C", "12 m/s, 50°C"]
    bars = ax.barh(labels, [env[k]["maximum_lateral_displacement_m"] * 1000 for k in keys], color=blue)
    ax.bar_label(bars, fmt="%.2f mm", padding=5, fontsize=10)
    ax.invert_yaxis(); ax.set_xlim(0, max(b.get_width() for b in bars) * 1.27)
    ax.set(title="11A · Wind changes the lateral deflection", xlabel="Largest lateral displacement (mm)")
    ax.grid(True, axis="x"); ax.set_axisbelow(True)

    motion = read("10b", "supported_motion_time_history.json")
    commanded_rise = motion[0]["commanded_rise_m"]
    ax = axes[2, 0]
    ax.plot([r["elapsed_i2_2c_s"] for r in motion], [r["rise_m"] for r in motion], color=blue)
    ax.axhline(commanded_rise, color=amber, linestyle="--", label=f"{commanded_rise:.2f} m command")
    ax.set(title="Shared moving model · Short supported ascent", xlabel="Time in ascent checkpoint (s)", ylabel="Rise from starting position (m)")
    ax.legend(loc="lower right", fontsize=10); ax.grid(True)

    summary = read("11b", "summary.json")["audit"]
    ax = axes[2, 1]
    counts = [1, len(summary["logic_stop_cases"]), len(summary["hazardous_cases"])]
    bars = ax.barh(["Nominal replay", "Stop logic + feedback", "Hazard / support required"], counts, color=[blue, amber, red])
    ax.bar_label(bars, labels=[str(n) for n in counts], padding=5)
    ax.invert_yaxis(); ax.set_xlim(0, max(counts) + 4)
    ax.set(title="11B · Passing tests include hazardous outcomes", xlabel="Named cases (29 total)")
    ax.grid(True, axis="x"); ax.set_axisbelow(True)
    fig.get_layout_engine().set(rect=(0, .04, 1, .94))
    fig.text(.04, .015, "Provisional inputs. These are component benchmarks, overlays and a supervisory replay; fault-response mechanics are still unintegrated.", fontsize=10)
    fig.savefig(OUT / "checkpoint-evidence.png", dpi=160)
    fig.savefig(OUT / "checkpoint-evidence.svg")
    svg_path = OUT / "checkpoint-evidence.svg"
    svg_path.write_text("\n".join(line.rstrip() for line in svg_path.read_text(encoding="utf-8").splitlines()) + "\n", encoding="utf-8")
    plt.close(fig)

    cases = summary["fault_cases"]
    named = [(name, row) for name, row in cases.items() if row["detector"] != "NONE"]
    fig, ax = plt.subplots(figsize=(13, 12), layout="constrained")
    labels = []
    for index, (name, row) in enumerate(named):
        labels.append(name.replace("_", " "))
        delay = row["detection_latency_s"] * 1000
        color = red if row["hazardous_outcome"] else blue
        ax.plot([0, delay], [index, index], color=color, linewidth=2)
        ax.scatter([delay], [index], color=color, marker="X" if row["hazardous_outcome"] else "o", s=45, zorder=3)
    ax.axvline(150, color=amber, linestyle="--", linewidth=1, label="Declared detection ceiling: 150 ms")
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis(); ax.set_xlim(-8, 165)
    ax.set_xlabel("Fault detection latency after injection (ms)")
    fig.suptitle("Stage 11B · Detection timing and terminal classification", x=.03, ha="left", fontsize=18)
    ax.grid(True, axis="x")
    ax.legend(handles=[Line2D([], [], color=blue, marker="o", linestyle="none", label="Stop command + assumed feedback"), Line2D([], [], color=red, marker="X", linestyle="none", label="Hazard / external support required"), Line2D([], [], color=amber, linestyle="--", label="150 ms detection ceiling")], loc="lower right", fontsize=10)
    fig.get_layout_engine().set(rect=(0, .04, 1, .94))
    fig.text(.03, .015, "Immediate cases are detected at the aligned sample; off-grid tests bound sampling delay. Detection latency does not measure stopping time.", fontsize=10)
    fig.savefig(OUT / "fault-detection-timeline.png", dpi=150)
    plt.close(fig)
    (OUT / "figure-source-manifest.json").write_text(json.dumps({"renderer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "matplotlib": matplotlib.__version__, "sources": SOURCES}, indent=2) + "\n")
    print(OUT)


if __name__ == "__main__": main()

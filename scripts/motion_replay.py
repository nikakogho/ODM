"""Export the seven archived preattached, pad-assisted climbs. No new integration."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

from simulation.src.odm_sim.stage08a_multibody_3d import add, rotate, sub


ROOT = Path(__file__).resolve().parents[1]
REPORT = "work/contact-first-report-v1/summary.json"
DIGEST = "4942b1723e39711054ae1e6074ee055c4758d681af5589e4f66e1122712ffd0b"
PHASES = ("I2_2C_VERIFY", "BRAKE_RELEASE", "ASCENT", "TARGET_SETTLE", "BRAKE_HOLD")


def verified(path, digest):
    raw = (ROOT / path).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Changed archive: {path}")
    return json.loads(raw)


def join_samples(frames, samples):
    """Each archive contains two t=0 samples with different controller targets."""
    by_time = {}
    for s in samples:
        t = s["elapsed_i2_2c_s"]
        if t in by_time:
            ignore = {"left_target_tension_n", "right_target_tension_n"}
            if t or any(s[k] != by_time[t][k] for k in s.keys() - ignore):
                raise ValueError("Conflicting or repeated sensor sample")
        by_time[t] = s
    times = [f["elapsed_s"] for f in frames]
    if (len(samples) != len(frames)+1 or times != sorted(by_time)
            or times[0] != 0 or max(b-a for a, b in zip(times, times[1:])) > .0200001):
        raise ValueError("Unmatched or out-of-order timeline")
    return [(f, by_time[f["elapsed_s"]]) for f in frames]


def vec(values, digits=8):
    return [round(v, digits) or 0 for v in values]


def export_run(row, source, digest, receipt):
    summary = row["summary"]
    inputs = row["inputs"]
    body, geom = inputs["body"], inputs["geometry"]
    target = summary["commanded_rise_m"]
    if not (row["execution_completed"] and row["passed_numerical_gates"] and
            row["fault_requested"] == "none" and row["dt_s"] == .0005 and
            summary["completed"] and summary["holding_brakes_applied_at_terminal"] and
            receipt["decision"]["reduced_pad_pass"] and receipt["dt_s"] == row["dt_s"] and
            receipt["person_kg"] == inputs["person"]["mass_kg"] and
            receipt["rise_m"] == summary["achieved_rise_m"] and
            receipt["overshoot_m"] == summary["maximum_height_overshoot_m"] and
            receipt["peak_tension_N"] == summary["maximum_tension_n"]):
        raise ValueError("Not the reviewed nominal run")
    frames, phases, states = [], {}, {}
    max_joint_gap = 0.
    anchors = {}
    for f, s in join_samples(row["frames"], row["samples"]):
        t = round(f["elapsed_s"], 7)
        phase, state = f["phase"], s["supervisor_state"]
        phases.setdefault(phase, t)
        states.setdefault(state, t)
        if (f["com_m"] != s["com_m"] or f["com_velocity_m_per_s"] != s["com_velocity_m_per_s"]
                or f["absolute_s"] != s["absolute_time_s"] or f["fault"] != "NONE"
                or s["fault_code"] != "NONE" or s["wall_cop_m"][2] != geom["wall_plane_z_m"]
                or s["ground_normal_n"] != 0 or s["wall_normal_n"] <= 0
                or abs(s["rise_m"] - (f["com_m"][1]-summary["initial_com_m"][1])) > 1e-10):
            raise ValueError("Sensor / frame mismatch")
        y = f["body_state_26"]
        lower, upper, lq, uq = y[:3], y[13:16], y[3:7], y[16:20]
        joint = add(lower, rotate(lq, body["lower_com_to_joint_local_m"]))
        joint2 = sub(upper, rotate(uq, body["joint_to_upper_com_local_m"]))
        max_joint_gap = max(max_joint_gap, math.dist(joint, joint2))
        if (lower != f["lower_com_m"] or upper != f["upper_com_m"] or max_joint_gap > 1e-9
                or max(abs(math.hypot(*q)-1.) for q in (lq, uq)) > 1e-9):
            raise ValueError("Invalid body pose")
        frame = dict(t=t, phase=phase, supervisor_state=state,
                     rise=round(s["rise_m"], 9), vy=round(f["com_velocity_m_per_s"][1], 9),
                     wall_n=round(s["wall_normal_n"], 6), cop=vec(s["wall_cop_m"]),
                     com=vec(f["com_m"]), lower=vec(lower), upper=vec(upper), joint=vec(joint),
                     lower_q=vec(lq, 10), upper_q=vec(uq, 10), brake=round(f["brake_fraction"], 8),
                     supervisor_brake=round(s["brake_fraction"], 8))
        for side in ("left", "right"):
            line = f["lines"][side]
            eye = add(lower, rotate(lq, geom[side+"_eye_lower_local_m"]))
            if (line["tension_n"] != s[side+"_tension_n"] or math.dist(eye, line["eye_m"]) > 1e-9
                    or line["anchor_m"] != anchors.setdefault(side, line["anchor_m"])):
                raise ValueError("Line endpoint or tension mismatch")
            frame[side+"_n"] = round(line["tension_n"], 6)
            frame[side+"_eye"] = vec(line["eye_m"])
            frame[side+"_anchor"] = vec(line["anchor_m"])
        frames.append(frame)
    if (tuple(phases) != PHASES or tuple(states) != PHASES
            or abs(frames[-1]["t"] - summary["elapsed_time_s"]) > 1e-8
            or abs(frames[-1]["rise"] - receipt["rise_m"]) > 1e-8
            or max(f["rise"] for f in frames) > target+receipt["overshoot_m"]+1e-8
            or max(max(f["left_n"], f["right_n"]) for f in frames) > receipt["peak_tension_N"]+1e-6):
        raise ValueError("Timeline does not reconcile with summary")
    return dict(person_kg=int(receipt["person_kg"]), source=source, sha256=digest,
                duration_s=frames[-1]["t"], target_m=target, phase_start_s=phases,
                supervisor_start_s=states, ascent_start_s=phases["ASCENT"],
                hold_start_s=phases["BRAKE_HOLD"], terminal_state=summary["terminal_state"],
                final_rise_m=receipt["rise_m"], overshoot_m=receipt["overshoot_m"],
                peak_tension_n=receipt["peak_tension_N"], max_joint_gap_m=max_joint_gap,
                frames=frames)


def report():
    index = verified(REPORT, DIGEST)
    runs = []
    for kg in range(60, 121, 10):
        name = f"contact-first-original-{kg}kg-none"
        entry, = (r for r in index["cases"] if r["name"] == name and r["dt_s"] == .0005)
        digest = index["input_receipt_hashes"][entry["path"]]
        source = entry["path"].replace("\\", "/")
        row = verified(source, digest)
        setup = (row["inputs"]["geometry"]["wall_plane_z_m"], row["inputs"]["equipment"]["mass_kg"])
        if not runs:
            reference = setup
        if row["name"] != name or setup != reference:
            raise ValueError("Inconsistent setup")
        runs.append(export_run(row, source, digest, entry))
    return dict(scope=__doc__, source_index=REPORT, source_sha256=DIGEST,
                axes="World metres. X lateral, Y up, +Z towards wall. Wall reaction along -Z.",
                quaternions="Hamilton [w,x,y,z], body-local to world",
                wall_z_m=reference[0], equipment_kg=reference[1], runs=runs)


def render(data):
    def encode(x):
        return json.dumps(x, allow_nan=False, separators=(",", ":"))
    blocks = []
    for run in data["runs"]:
        fields = {k: v for k, v in run.items() if k != "frames"}
        frames = ",\n".join(map(encode, run["frames"]))
        blocks.append(encode(fields)[:-1] + ',"frames":[\n' + frames + '\n]}')
    header = {k: v for k, v in data.items() if k != "runs"}
    return encode(header)[:-1] + ',"runs":[\n' + ",\n".join(blocks) + '\n]}\n'


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(render(report()), encoding="utf-8", newline="\n")

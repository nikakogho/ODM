"""Replay the seven simulated climbs with a shared contact spacing and a separate starting pose for each mass."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

from scripts import motion_replay as motion
from simulation.src.odm_sim.stage08a_multibody_3d import quat_normalize, rotate


ROOT = motion.ROOT
SUMMARY = "work/span-motion-v1/summary.json"
SUMMARY_SHA = "7de26f18c7a8614979a10e2dd6681044e38e0a1834041b19ca1e46948d66a910"
TRACES = ROOT / "tmp/span-motion-v1"
SCENARIO = "simulation/scenarios/integration_i2_supported_transition_3d.json"
SCENARIO_SHA = "8e6e9aa31b4d245b9b4b9a9d2658b5897b5f77fef059e7fe06024c5fe089299a"


def contact_law():
    wall = motion.verified(SCENARIO, SCENARIO_SHA)["wall_contact"]
    return {key: wall[key]["value"] for key in (
        "plane_z", "normal_stiffness", "normal_damping", "normal_capacity",
        "contact_half_width", "contact_half_height")}


def contacts(state, tips, law):
    """Independently reconstruct each row from the lower body's full-precision state."""
    q = quat_normalize(state[3:7])
    result = []
    for tip in tips:
        rx, ry, rz = rotate(q, tip)
        point = [state[0] + rx, state[1] + ry, law["plane_z"]]
        depth = state[2] + rz - point[2]
        speed = state[9] + (state[10]*ry - state[11]*rx)
        load = 0.
        if depth > 0:
            elastic = law["normal_stiffness"]*depth
            damping = law["normal_damping"]*max(0., speed)
            load = min(law["normal_capacity"], elastic+damping)/2
        result.append((point, load, depth))
    return result


def verify_contacts(frame, sample, audit, law):
    low, high = contacts(frame["body_state_26"], audit["local_tips_m"], law)
    if not (low[0][1] < high[0][1] and min(low[1], high[1]) > 0):
        raise ValueError("Unordered or unloaded contact")
    total = low[1] + high[1]
    centre = [(low[1]*a + high[1]*b)/total for a, b in zip(low[0], high[0])]
    com = frame["com_m"]
    usage = max(2*max(low[1], high[1])/law["normal_capacity"],
                abs(centre[0]-com[0])/law["contact_half_width"],
                abs(centre[1]-com[1])/law["contact_half_height"])
    if not (abs(total - sample["wall_normal_n"]) < 1e-8
            and math.dist(centre, sample["wall_cop_m"]) < 1e-10
            and abs(max(low[2], high[2]) - sample["wall_penetration_m"]) < 1e-12
            and abs(usage - sample["wall_utilization"]) < 1e-10
            and min(low[1], high[1])/total >= audit["minimum_share"] - 1e-12
            and all(row[1] >= bound-1e-8 for row, bound in zip(
                (low, high), audit["minimum_normal_N"], strict=True))):
        raise ValueError("Reconstructed loads disagree with the logged wall or audit")
    return dict(low_contact=motion.vec(low[0]), high_contact=motion.vec(high[0]),
                low_n=round(low[1], 6), high_n=round(high[1], 6))


def paired_samples(samples):
    """The first t=0 entry predates the contact substitution. Use the second for display."""
    old, new = samples[:2]
    changed = {k for k in old if old[k] != new[k]}
    allowed = {"wall_normal_n", "wall_cop_m", "wall_penetration_m", "wall_utilization",
               "left_target_tension_n", "right_target_tension_n"}
    if not (old.keys() == new.keys() and changed <= allowed
            and old["elapsed_i2_2c_s"] == new["elapsed_i2_2c_s"] == 0
            and abs(old["wall_normal_n"]-new["wall_normal_n"]) < 1e-7
            and math.dist(old["wall_cop_m"], new["wall_cop_m"]) < 1e-9):
        raise ValueError("Inconsistent zero-time samples")
    # Preserve the duplicate timestamp contract of motion.export_run without altering the log.
    return [new, *samples[1:]]


def verify_trace(raw, record):
    for name, data in (("input_hash", raw["inputs"]), ("initialization_hash", raw["initialization"]),
                       ("trajectory_hash", raw["samples"]), ("frames_hash", raw["frames"]),
                       ("initial_frame_hash", raw["frames"][:1])):
        encoded = json.dumps(data, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()
        if sha256(encoded).hexdigest() != record[name]:
            raise ValueError("Trace mismatch at " + name)
    if (raw["failure"] or raw["name"] != record["name"] or raw["summary"] != record["summary"]
            or raw["energy"] != record["energy"] or raw["numerical_gates"] != record["numerical_gates"]):
        raise ValueError("Unexpected trace outcome")


def export_run(raw, record, source, digest, law):
    verify_trace(raw, record)
    summary = record["summary"]
    receipt = dict(person_kg=record["kg"], dt_s=record["dt_s"],
                   decision={"reduced_pad_pass": record["decision"]["reduced_pad_case_passed"]},
                   rise_m=summary["achieved_rise_m"], overshoot_m=summary["maximum_height_overshoot_m"],
                   peak_tension_N=summary["maximum_tension_n"])
    samples = paired_samples(raw["samples"])
    run = motion.export_run(dict(raw, samples=samples), source, digest, receipt)
    masses = raw["initialization"]["derived"]
    a, b = masses["lower_mass_kg"], masses["upper_mass_kg"]
    for frame, original, sample in zip(run["frames"], raw["frames"], samples[1:], strict=True):
        state = original["body_state_26"]
        for i, key in ((0, "com_m"), (7, "com_velocity_m_per_s")):
            centre = [(a*state[j]+b*state[j+13])/(a+b) for j in range(i, i+3)]
            if math.dist(centre, sample[key]) > 1e-10:
                raise ValueError("Inconsistent mass-weighted state")
        frame.update(verify_contacts(original, sample, summary["row_audit"], law))
    return run


def records():
    index = motion.verified(SUMMARY, SUMMARY_SHA)
    selected = [r for r in index["rows"] if r["dt_s"] == .0005]
    if not (index["sources_unchanged"] and index["retain_for_modelling"]
            and [r["kg"] for r in selected] == list(range(60,121,10))
            and all(all(r["checks"].values()) for r in selected)):
        raise ValueError("Expected the seven reviewed nominal cases")
    reference = selected[3]["summary"]["row_audit"]["local_tips_m"]
    for record in selected:
        tips = record["summary"]["row_audit"]["local_tips_m"]
        if abs(math.dist(*tips)-math.dist(*reference)) > 1e-12:
            raise ValueError("Different spacing")
    return selected


def report(traces=TRACES):
    law = contact_law()
    runs = []
    for record in records():
        filename = f'{record["kg"]:g}kg-0.5ms.json'
        if filename != record["trace_file"]:
            raise ValueError("Unexpected trace name")
        payload = (traces / filename).read_bytes()
        raw = json.loads(payload)
        setup = raw["inputs"]
        if setup["geometry"]["wall_plane_z_m"] != law["plane_z"]:
            raise ValueError("Inconsistent wall plane")
        if not runs:
            equipment = setup["equipment"]["mass_kg"]
        if setup["equipment"]["mass_kg"] != equipment:
            raise ValueError("Equipment changed across cases")
        source = (TRACES / filename).relative_to(ROOT).as_posix()
        runs.append(export_run(raw, record, source, sha256(payload).hexdigest(), law))
    return dict(scope=__doc__, source_index=SUMMARY, source_sha256=SUMMARY_SHA,
                axes="World metres. X lateral, Y up, +Z towards wall. Wall reaction along -Z.",
                quaternions="Hamilton [w,x,y,z], body-local to world",
                wall_z_m=law["plane_z"], equipment_kg=equipment, runs=runs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--traces", type=Path, default=TRACES)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(motion.render(report(args.traces)), encoding="utf-8", newline="\n")

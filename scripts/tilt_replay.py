"""Archive export of matched lower-body deviations through the first sampled fault."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts.motion_replay import ROOT, join_samples, vec, verified
from simulation.src.odm_sim import stage08a_multibody_3d as body


SUMMARY = "work/contact-passive-v1/summary.json"
SUMMARY_SHA = "9d19f2de665f19a92ab1d0f4e015b332705c14c299855025278714db13bf3d4f"
CHECKPOINT = "simulation/results/integration_i2/candidate_braced_hold_3d/i2_1_checkpoint.json"
CHECKPOINT_SHA = "eb7913e0885b9329264f41631e6ecb40e42c0450e8df4b411f8f3939a9e69b07"
ACTIVE = "work/contact-first-mass-range-v1/contact-first-original-90kg-none.json"
ASCENT = "simulation/scenarios/integration_i2_supported_ascent_3d.json"
FIXED_PREFIX_SHA = "e74a1b276942d1b9db5eff066cc96e4689460cf9520c425a7df750211ab0a6f1"
TRACE = ROOT / "tmp/contact-passive-v1/fixed-90kg-0.5ms.json"


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def tilt(q, reference):
    # Same normalisations and order as _kinematics then _whole_orientation_error.
    relative = body.quat_mul(body.quat_normalize(q), body.quat_conjugate(body.quat_normalize(reference)))
    return body.norm(body.quat_rotation_vector(relative))


def validate(row, record):
    for key, data in (("input_hash", row["inputs"]), ("initialization_hash", row["initialization"]),
                      ("initial_frame_hash", row["frames"][:1]), ("trajectory_hash", row["samples"])):
        if digest(data) != record[key]:
            raise ValueError(f"Trace does not match {key}")
    if row["dt_s"] != .0005 or row["summary"] != record["summary"] or row["failure"]:
        raise ValueError("Trace setup or result mismatch")


def report(trace):
    summary = verified(SUMMARY, SUMMARY_SHA)
    manifest = summary["source_manifest"]
    active = verified(ACTIVE, manifest[ACTIVE])
    fixed = json.loads(trace.read_bytes())
    baseline, failure = (next(r for r in summary[k] if r["kg"] == 90 and r["dt_s"] == .0005)
                         for k in ("active", "fixed"))
    validate(active, baseline)
    validate(fixed, failure)
    if not (summary["sources_unchanged"] and summary["active_reproduced"]
            and failure["matched_start"] and failure["held_offset"]
            and active["frames"][0] == fixed["frames"][0]):
        raise ValueError("Unmatched control")
    ref = verified(CHECKPOINT, CHECKPOINT_SHA)["runtime"]["body_state_26"][3:7]
    limit = verified(ASCENT, manifest[ASCENT])["fault_detection"]["maximum_body_tilt"]["value"]
    transition = next(x for x in failure["transitions"] if x["state"][1] != "NONE")
    stop = transition["sampled_s"]
    fault = transition["state"][1]
    prefix = [f for f in fixed["frames"] if f["elapsed_s"] <= stop]
    samples = [s for s in fixed["samples"] if s["elapsed_i2_2c_s"] <= stop]
    if digest(prefix) != FIXED_PREFIX_SHA or stop != 3.86 or fault != "BODY_TILT_LIMIT":
        raise ValueError("Unexpected fixed frame prefix or fault")
    # The duplicate t=0 sample recomputes unused utilization to round-off.
    u = samples[0]["wall_utilization"]
    if abs(samples[1]["wall_utilization"] - u) > 1e-14:
        raise ValueError("Unexpected duplicate utilization change")
    samples[1] = dict(samples[1], wall_utilization=u)
    run = fixed["inputs"]
    offset = fixed["summary"]["height_check"]["offset_m"]
    frames = []
    for i, (f, s) in enumerate(join_samples(prefix, samples)):
        control = active["frames"][i]
        if (control["elapsed_s"] != f["elapsed_s"] or control["fault"] != "NONE"
                or s["fault_code"] != f["fault"] or s["com_m"] != f["com_m"]
                or f["com_velocity_m_per_s"] != s["com_velocity_m_per_s"]
                or abs(s["wall_cop_m"][1]-f["com_m"][1]-offset) > 1e-10):
            raise ValueError("Lost timing, mass centre or fixed contact")
        y = f["body_state_26"]
        lower, upper, lq, uq = y[:3], y[13:16], y[3:7], y[16:20]
        joint = body.add(lower, body.rotate(lq, run["body"]["lower_com_to_joint_local_m"]))
        other = body.sub(upper, body.rotate(uq, run["body"]["joint_to_upper_com_local_m"]))
        if body.norm(body.sub(joint, other)) > 1e-9:
            raise ValueError("Inconsistent joint location")
        frame = dict(t=round(f["elapsed_s"], 7), phase=f["phase"], supervisor_state=s["supervisor_state"],
                     fault=f["fault"], rise=round(s["rise_m"], 9), vy=round(f["com_velocity_m_per_s"][1], 9),
                     wall_n=round(s["wall_normal_n"], 6), cop=vec(s["wall_cop_m"]), com=vec(f["com_m"]),
                     lower=vec(lower), upper=vec(upper), joint=vec(joint), lower_q=vec(lq, 10), upper_q=vec(uq, 10),
                     brake=round(f["brake_fraction"], 8), supervisor_brake=round(s["brake_fraction"], 8),
                     tilt_rad=tilt(lq, ref), active_tilt_rad=tilt(control["body_state_26"][3:7], ref))
        for side in ("left", "right"):
            line = f["lines"][side]
            if line["tension_n"] != s[side+"_tension_n"]:
                raise ValueError("Inconsistent line tension")
            frame[side+"_n"] = round(line["tension_n"], 6)
            frame[side+"_eye"] = vec(line["eye_m"])
            frame[side+"_anchor"] = vec(line["anchor_m"])
        frames.append(frame)
    if not (all(f["fault"] == "NONE" for f in frames[:-1]) and frames[-1]["fault"] == fault
            and frames[-2]["tilt_rad"] <= limit < frames[-1]["tilt_rad"]):
        raise ValueError("Unexpected first recorded fault")
    return dict(person_kg=90, wall_z_m=run["geometry"]["wall_plane_z_m"],
                equipment_kg=run["equipment"]["mass_kg"], limit_rad=limit,
                fault_sample_s=stop, fault_code=fault, offset_m=offset,
                reference_q=ref, checkpoint_sha256=CHECKPOINT_SHA, summary_sha256=SUMMARY_SHA,
                fixed_prefix_sha256=FIXED_PREFIX_SHA, active_sha256=manifest[ACTIVE],
                fixed=dict(person_kg=90, duration_s=stop, target_m=fixed["summary"]["commanded_rise_m"],
                           frames=frames))


def render(data):
    def encode(x):
        return json.dumps(x, separators=(",", ":"), allow_nan=False)
    run = data["fixed"]
    prefix = encode({k: v for k, v in data.items() if k != "fixed"})[:-1]
    meta = encode({k: v for k, v in run.items() if k != "frames"})[:-1]
    return prefix + ',"fixed":' + meta + ',"frames":[\n' + ",\n".join(map(encode, run["frames"])) + '\n]}}\n'


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, default=TRACE)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(render(report(args.trace)), encoding="utf-8", newline="\n")

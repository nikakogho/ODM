"""Compare four new 0.125 ms shared-contact runs to the archived 0.25 ms results."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path

from scripts import frame_audit, span_disturbance as study


ROOT = study.ROOT
PROTOCOL = ROOT / "work/span-refine-v1/protocol.json"
PLAN = json.loads(PROTOCOL.read_bytes())
LIMITS = PLAN["limits"]
TRACES = ROOT / "tmp/span-refine-v1"
PRIOR = study.STUDY / "verified.json"
PRIOR_SHA = "95dbd62f9fdef4b6d53a5d703e87654174dde351e5eda550facbe03b10d0bfac"
GRID = [(kg, sign, .000125) for sign in (0, 1) for kg in (110, 120)]
REF_DT = .00025
nominal = study.nominal
digest = study.DIGEST


def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as fp:
        json.dump(data, fp, indent=2, allow_nan=False)
        fp.write("\n")


def reference_data():
    hashes, pair, poses, refs = study.sources()
    original = study.span_replay.motion.verified(PRIOR, PRIOR_SHA)
    if (original["hashes"] != hashes or not original["sources_unchanged"]
            or PLAN["cases_kg_sign_dt_s"] != list(map(list, GRID))
            or PLAN["reference_dt_s"] != REF_DT
            or any(nominal.LIMITS[key] != value for key, value in LIMITS.items() if key in nominal.LIMITS)):
        raise ValueError("Changed reference, grid or thresholds")
    old = {}
    jobs = []
    for kg, sign, dt in GRID:
        control = refs[kg, REF_DT]
        raw = json.loads((study.span_replay.TRACES / control["trace_file"]).read_bytes())
        study.span_replay.verify_trace(raw, control)
        if not all(nominal.assess(control, control).values()):
            raise ValueError("Nominal reference rejected")
        prior = control
        if sign:
            prior, = (r for r in original["rows"] if (r["kg"], r["sign"], r["dt_s"]) == (kg,sign,REF_DT))
            if not all(prior["checks"][k] for k in ("repeat","common_prefix","geometry","exposure","matched_start")):
                raise ValueError("Unmatched reference")
        old[kg, sign] = prior
        cfg = nominal.screen.inputs.validate(raw["inputs"])
        jobs.append((kg, sign, dt, pair, poses[kg], cfg, control["name"]))
    for file in (PROTOCOL, PRIOR, Path(__file__), Path(frame_audit.__file__)):
        hashes[file.relative_to(ROOT).as_posix()] = sha256(file.read_bytes()).hexdigest()
    return hashes, old, jobs


def filename(kg, sign):
    return f"{kg}kg-{'positive' if sign else 'control'}-0.125ms.json"


def run_case(job):
    kg, sign, dt, pair, pose, cfg, name = job
    p = nominal.screen.inputs.p
    d,x,eyes,_ = p.prepare_reference(p.load_inputs(p.ROOT/"scenarios/stage_12a1_shared_timeline.json"))
    amplitude = kg*study.GRAVITY*sign*study.PLAN["equivalent_offset_m"]
    world = partial(study.Disturbed, pair=pair, setting=pose, amplitude=amplitude)
    raw = nominal.screen.run_case(d,x,eyes,cfg,name,"none",None,dt,world_class=world)
    path = TRACES / filename(kg, sign)
    with path.open("x", encoding="utf-8") as fp:
        json.dump(raw, fp, allow_nan=False)
    print(path.name, raw["elapsed_s"], raw["failure"], raw.get("summary",{}).get("fault_code"), flush=True)
    return dict(file=path.name, sha256=sha256(path.read_bytes()).hexdigest(),
                frames=digest(raw["frames"]), samples=digest(raw.get("samples")))


def execute():
    hashes, _, jobs = reference_data()
    TRACES.mkdir(parents=True, exist_ok=False)
    write(TRACES/"sources.json", hashes)
    with ProcessPoolExecutor(max_workers=4, mp_context=mp.get_context("spawn")) as pool:
        files = list(pool.map(run_case, jobs, timeout=1800))
    write(TRACES/"receipts.json", files)


def trace_check(raw, tips):
    audit = frame_audit.classify(raw)
    law = study.span_replay.contact_law()
    errors = []
    first_zero = None
    for f,s in zip(raw["frames"][:audit["paired"]], raw["samples"][1:], strict=True):
        lower,upper = study.span_replay.contacts(f["body_state_26"], tips, law)
        errors.append(abs(lower[1]+upper[1]-s["wall_normal_n"]))
        if first_zero is None and lower[1] == 0:
            first_zero = f["elapsed_s"]
    return dict(audit, first_lower_zero_s=first_zero, max_error_N=max(errors),
                gap_s=audit["terminal_s"]-audit["last_sample_s"])


def assess(raw, prior, sign, receipt):
    row = dict(nominal.baseline.compact(raw), sign=sign, trace=receipt, elapsed_s=raw["elapsed_s"])
    if not raw["execution_completed"]:
        return dict(row, verification={"execution":False})
    row["checks"] = nominal.assess(row, dict(prior,dt_s=row["dt_s"]))
    a = row["summary"]["moment_audit"]
    tips = row["summary"]["row_audit"]["local_tips_m"]
    amplitude = row["kg"]*study.GRAVITY*sign*study.PLAN["equivalent_offset_m"]
    prefix = [f for f in raw["frames"] if f["elapsed_s"] <= study.PLAN["onset_s"]+1e-9]
    row["prefix"] = dict(count=len(prefix), hash=digest(prefix))
    verification = row["verification"] = {k:row["checks"][k] for k in
                                          ("matched_start","initial_wrench","complete_audit","power","span")}
    verification.update(geometry=digest(tips)==digest(prior["summary"]["row_audit"]["local_tips_m"]),
                        no_other_support=all(row["decision"]["checks"][k] for k in ("no_brace","no_ground")),
                        prefix_count=len(prefix)==76 and prefix[-1]["elapsed_s"]==study.PLAN["onset_s"],
                        exposure=a["reached_plateau"] and a["evaluations"]==a["expected"]==a["derivatives"]
                        and a["amplitude_Nm"]==amplitude and a["peak_Nm"]==abs(amplitude)
                        and a["clock_error_s"] < LIMITS["maximum_clock_error_s_exclusive"]
                        and a["impulse_error_Nms"] < LIMITS["maximum_impulse_error_Nms_exclusive"])
    try:
        trace = row["alignment"] = trace_check(raw,tips)
        verification["trace"] = (trace["frames_hash"]==receipt["frames"]
                                 and trace["trajectory_hash"]==receipt["samples"]
                                 and trace["max_error_N"] < LIMITS["maximum_wall_error_N_exclusive"])
    except ValueError as exc:
        verification["trace"] = False
        row["alignment_error"] = str(exc)
    return row


def tilt(row):
    return next((v["sampled_s"] for v in row["transitions"] if v["state"][1]=="BODY_TILT_LIMIT"), None)


def compare(prior, row):
    pair = nominal.baseline.pair(prior,row)
    history = prior.get("reactions",{}).get("time_and_forces_s_N_N",[])
    return dict(pair, kg=row["kg"], sign=row["sign"], reference_dt_s=prior["dt_s"], dt_s=row["dt_s"],
                reference_tilt_s=tilt(prior), tilt_s=tilt(row),
                reference_lower_zero_s=next((t for t,lo,_ in history if lo==0),None),
                lower_zero_s=row.get("alignment",{}).get("first_lower_zero_s"))


def report():
    hashes, old, _ = reference_data()
    unchanged = hashes == json.loads((TRACES/"sources.json").read_bytes())
    receipts = json.loads((TRACES/"receipts.json").read_bytes())
    rows, pairs, controls = [], [], {}
    for (kg,sign,dt), receipt in zip(GRID,receipts,strict=True):
        path = TRACES/filename(kg,sign)
        raw = study.span_replay.motion.verified(path, receipt["sha256"])
        if (receipt["file"]!=path.name or raw["dt_s"]!=dt or raw["inputs"]["person"]["mass_kg"]!=kg
                or digest(raw["frames"])!=receipt["frames"] or digest(raw.get("samples"))!=receipt["samples"]):
            raise ValueError("Incorrect or changed local trace")
        prior = old[kg,sign]
        row = assess(raw,prior,sign,receipt)
        if sign:
            row["verification"]["matched_prefix"] = "prefix" in row and row["prefix"]==controls[kg].get("prefix")
        else:
            controls[kg] = row
            row["verification"]["nominal"] = all(row.get("checks",{"mission":False}).values())
        rows.append(row)
        pairs.append(compare(prior,row))
    return dict(scope=PLAN["scope"],hashes=hashes,sources_unchanged=unchanged,rows=rows,comparisons=pairs,
                numerical_agreement=unchanged and all(all(r["verification"].values()) for r in rows)
                and all(p["agreement"] for p in pairs),
                both_positive_missions_passed=all(r["decision"]["reduced_pad_case_passed"] for r in rows if r["sign"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="Run once and save full traces before auditing")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or (args.run and TRACES.exists()):
        parser.error("Fresh paths required")
    if args.run:
        execute()
    result = report()
    write(args.output, result)
    print(result["comparisons"], result["numerical_agreement"])

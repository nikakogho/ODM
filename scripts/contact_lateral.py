"""Full 3D static counterexamples with fixed orientations. Virtual surrogates only."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from scripts import contact_mass as mass
from scripts.contact_fixture_design import CONFIG, ROOT, reconstruct, unit

PLAN = ROOT / "work/contact-lateral-v1/protocol.json"
LAYOUTS = ROOT / "work/contact-centre-v1/summary.json"
SIGNS = (-1, 1)
MIRROR = [1, 0, 3, 2, 5, 4, 6, 8, 7, 10, 9]


def necessary_shift(c, p, e, d):
    s = c["eye_half_width_m"]
    return (c["anchor_half_width_m"] - s) * p * d / (s * (p + e))


def split(loads):
    """Choose a nonnegative 2 x 2 table if one exists, preserving both margins."""
    wall = loads[-4:].reshape(2, 2)
    if wall.sum() <= 0:
        raise ValueError("Expected compressive net wall reaction")
    # Rank ten and the explicit checkerboard null mode establish that all
    # solutions share these margins. A negative margin precludes feasibility.
    return np.outer(wall.sum(axis=1), wall.sum(axis=0)) / wall.sum()


def solve(c, p, e, rise, d, relaxed):
    shift = necessary_shift(c, p, e, d) if relaxed else 0.
    delta = np.array([shift, rise, 0.])
    centres = {"person": delta + c["person_com_m"] + [d, 0, 0],
               "equipment": delta + c["equipment_com_m"]}
    branches, length_changes = [], []
    for sign in SIGNS:
        eye = delta + [sign*c["eye_half_width_m"], c["eye_y_m"], c["eye_z_m"]]
        fixed = [sign*c["anchor_half_width_m"], c["anchor_y_m"], c["anchor_z_m"]]
        line = fixed - eye
        branches.append([("equipment", eye, unit(line))])
        length_changes.append(math.hypot(*line) - math.hypot(*(line + [shift, 0, 0])))
    for name in ("seat", "upper"):
        for sign in SIGNS:
            offset = delta + [sign*c["strap_half_width_m"], 0, 0]
            a, b = (offset + c[name+"_"+body+"_m"] for body in centres)
            u = unit(b-a)
            branches.append([("person", a, u), ("equipment", b, -u)])
    back = delta + c["back_contact_m"]
    z = np.array([0., 0., 1.])
    branches.append([("person", back, z), ("equipment", back, -z)])
    for y in c["roller_rows_y_m"]:
        for sign in SIGNS:
            point = delta + [sign*c["roller_half_width_m"], y, c["wall_z_m"]]
            branches.append([("equipment", point, -z)])

    a = np.zeros((12, len(branches)))
    gravity = []
    rhs = np.zeros(12)
    for i, (body, kg) in enumerate(zip(centres, (p, e))):
        rhs[6*i+1] = kg*c["gravity_m_s2"]
        gravity.append(dict(body=body, point_m=centres[body], force_N=-rhs[6*i:6*i+3]))
    for j, branch in enumerate(branches):
        for body, location, force in branch:
            i = 0 if body == "person" else 6
            a[i:i+3, j] = force
            a[i+3:i+6, j] = np.cross(location-centres[body], force)
    x, _, rank, _ = np.linalg.lstsq(a, rhs, rcond=None)
    if rank != 10 or np.max(abs(a[:, -4:] @ [1, -1, -1, 1])) > 1e-12:
        raise ValueError("Unrecognised null space")
    x[-4:] = split(x).ravel()
    explicit = gravity + [dict(body=body, point_m=point, force_N=force*magnitude)
                          for magnitude, branch in zip(x, branches)
                          for body, point, force in branch]
    independent = np.array(list(reconstruct(explicit, centres).values())).ravel()
    residual = a@x-rhs
    if max(abs(residual-independent)) > 1e-9:
        raise ValueError("Wrench reconstruction disagrees")
    tol = c["residual_tolerance"]
    worst = float(max(max(abs(independent)), max(abs(residual))))
    share = float(min(x[7:9].sum(), x[9:].sum())/x[7:].sum())
    balanced = worst < tol
    feasible = balanced and min(x) >= -tol and share >= c["minimum_row_share"]
    return dict(loads=x, residual=worst, balanced=balanced, feasible=bool(feasible),
                shift_mm=1000*shift, length_changes_mm=[1000*v for v in length_changes],
                row_share=share)


def poses():
    config = json.loads(CONFIG.read_bytes())
    plan = json.loads(mass.PROTOCOL.read_bytes())
    for layout in json.loads(LAYOUTS.read_bytes())["by_mass"]:
        e = layout["equipment_kg"]
        for index, (_, p, rise, original) in enumerate(mass.poses(config, plan)):
            c = deepcopy(original)
            lo, hi = c["roller_rows_y_m"]
            c["roller_rows_y_m"] = [v + layout["shift_in_row_spans"]*(hi-lo) for v in (lo, hi)]
            yield index, c, p, e, rise


def compare_centre(row, c, p, e, rise):
    prior = mass.checked(c, p, e, rise)["loads"]
    x = row["loads"]
    names = ["line_each_N", "line_each_N", "seat_pair_N", "upper_pair_N",
             "back_normal_N", "roller_low_N", "roller_high_N"]
    actual = [x[0], x[1], sum(x[2:4]), sum(x[4:6]), x[6], sum(x[7:9]), sum(x[9:])]
    error = max(abs(prior[name]-value) for name, value in zip(names, actual))
    if error >= c["residual_tolerance"] or not row["feasible"]:
        raise ValueError("Centred layout mismatch")
    return float(error)


def aggregate(rows):
    balanced = [r for r in rows if r["balanced"]]
    return dict(cases=len(rows), balanced=len(balanced),
                feasible=sum(r["feasible"] for r in rows),
                residual_range=[op(r["residual"] for r in rows) for op in (min, max)],
                minimum_balanced_force_N=min((float(min(r["loads"])) for r in balanced), default=None),
                minimum_balanced_row_share=min((r["row_share"] for r in balanced), default=None),
                maximum_abs_shift_mm=max(abs(r["shift_mm"]) for r in rows),
                maximum_abs_length_change_mm=max(abs(v) for r in rows for v in r["length_changes_mm"]))


def report():
    plan = json.loads(PLAN.read_bytes())
    offsets = plan["offsets_mm"]
    results = {key: [] for key in ("fixed", "relaxed")}
    centre_error = mirror_error = 0.
    for i, c, p, e, rise in poses():
        for mode, cases in results.items():
            grid = {d: solve(c, p, e, rise, d/1000, mode == "relaxed") for d in offsets}
            centre_error = max(centre_error, compare_centre(grid[0], c, p, e, rise))
            for d, row in grid.items():
                mirror = grid[-d]
                error = float(max(abs(row["loads"]-mirror["loads"][MIRROR])))
                if error >= 1e-7 or row["feasible"] != mirror["feasible"] or not np.allclose(
                        row["length_changes_mm"], mirror["length_changes_mm"][::-1], atol=1e-9, rtol=0):
                    raise ValueError("Mirror check failed")
                mirror_error = max(mirror_error, error)
                cases.append(dict(**row, offset_mm=d, pose_index=i, equipment_kg=e))
    paths = [PLAN, mass.PROTOCOL, CONFIG, LAYOUTS, Path(__file__).resolve(),
             ROOT/"scripts/contact_mass.py", ROOT/"scripts/contact_fixture_design.py"]
    summary = dict(scope=plan["scope"], max_centre_error_N=centre_error, max_mirror_error_N=mirror_error,
                   hashes={f.relative_to(ROOT).as_posix(): sha256(f.read_bytes()).hexdigest() for f in paths})
    for mode, cases in results.items():
        by_offset = [dict(offset_mm=d, **aggregate([r for r in cases if r["offset_mm"] == d]))
                     for d in offsets]
        worst = max(cases, key=lambda r: max(map(abs, r["length_changes_mm"])))
        fields = ("equipment_kg", "pose_index", "offset_mm", "shift_mm", "length_changes_mm")
        summary[mode] = dict(by_offset=by_offset,
                             off_centre=aggregate([r for r in cases if r["offset_mm"]]),
                             largest_line_change={k: worst[k] for k in fields})
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        output.write(json.dumps(result, indent=2, allow_nan=False)+"\n")
    for key in ("fixed", "relaxed"):
        print(key, result[key]["off_centre"])

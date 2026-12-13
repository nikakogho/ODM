"""Finite surrogate rear face against an ideal fixed carrier point. Statics only."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import root

from scripts import contact_relative as rel
from scripts.contact_fixture_design import ROOT, unit

PLAN = ROOT / "work/contact-face-v1/protocol.json"


def model(v, c, p, e, rise, d):
    phi, q, y, beta = v
    # Reuse the carrier pose, support lines and wall points without local pitch.
    centres, branches, errors, _ = rel.pose([phi, 0., 0., 0.], c, p, e, rise, d)
    R, P = rel.rotations(phi, beta)
    base = branches[6][0][1]
    normal = R @ P @ rel.Z
    tangent = np.array([q, y, 0.])
    back = np.array(c["back_contact_m"])

    def transform(x):
        return base + R @ P @ (x-back+tangent)

    centres["person"] = transform(np.array(c["person_com_m"])+[d, 0., 0.])
    branches[6] = [("person", base, normal), ("equipment", base, -normal)]
    for i, name in enumerate(rel.PAIRS):
        for j, sign in enumerate(rel.lat.SIGNS):
            k = 2+2*i+j
            off = np.array([sign*c["strap_half_width_m"], 0., 0.])
            aa, bb = (off+c[name+"_"+body+"_m"] for body in ("person", "equipment"))
            a, b = transform(aa), branches[k][1][1]
            u = unit(b-a)
            branches[k] = [("person", a, u), ("equipment", b, -u)]
            errors[k] = math.dist(a, b)-math.dist(aa, bb)
    return centres, branches, errors


def compatibility(v, c, p, e, rise, d):
    """Eliminate ten independent force channels, then test the two omitted equations."""
    centres, branches, errors = model(v, c, p, e, rise, d)
    # A fourth wall force is redundant for equality. Test signs after restoring it.
    matrix = np.zeros((12, 10))
    for j, branch in enumerate(branches[:10]):
        for body, point, (fx, fy, fz) in branch:
            i = 0 if body == "person" else 6
            x, y, z = point-centres[body]
            matrix[i:i+6, j] = [fx, fy, fz, y*fz-z*fy, z*fx-x*fz, x*fy-y*fx]
    # Normalise out total weight. Omit surrogate Fx and equipment Mz.
    b = np.zeros(12)
    b[1], b[7] = p/(p+e), e/(p+e)
    loads = np.linalg.solve(matrix[1:11], b[1:11])
    return [errors[2], errors[4], matrix[0]@loads, matrix[11]@loads]


def solve(plan, c, p, e, rise, d):
    args = (c, p, e, rise, d)
    fit = root(compatibility, np.zeros(4), args=args, method="hybr", tol=1e-11)
    phi, q, y, beta = fit.x
    centres, branches, errors = model(fit.x, *args)
    x, residual = rel.balance(c, p, e, centres, branches)
    low, high = x[7:9].sum(), x[9:].sum()
    share = min(low, high)/(low+high)
    margin = min(min(-q-plan["face_x_m"][0], plan["face_x_m"][1]+q),
                 min(-y-plan["face_y_m"][0], plan["face_y_m"][1]+y))
    tol = c["residual_tolerance"]
    error = max(map(abs, errors))
    valid = bool(max(abs(fit.fun)) < 1e-10 and residual < tol and error < 1e-9)
    forces = bool(min(x) >= -tol and share >= c["minimum_row_share"])
    return dict(valid=valid, within=bool(margin>=0), forces=forces, loads=x,
                feasible=bool(valid and forces and margin>=0), residual=float(residual),
                length_error_m=error, row_share=float(share), edge_mm=float(1000*margin),
                face_x_mm=float(-1000*q), face_y_mm=float(-1000*y),
                distance_mm=1000*math.hypot(q, y), pitch_rad=float(beta), roll_rad=float(phi))


def interference(plan, pitch):
    # A pitched *flat* face centred at a sliding point on a flat plane has
    # signed distances y*sin(pitch). This does not apply to a point contact.
    return 1000*max(0., *(-y*math.sin(pitch) for y in plan["face_y_m"]))


def aggregate(rows):
    valid = [r for r in rows if r["valid"]]
    return dict(cases=len(rows), feasible=sum(r["feasible"] for r in rows),
                numerical_failures=len(rows)-len(valid),
                force_failures=sum(not r["forces"] for r in valid),
                outside_face=sum(not r["within"] for r in valid),
                minimum_edge_mm=min((r["edge_mm"] for r in valid), default=None),
                minimum_share=min((r["row_share"] for r in valid), default=None),
                maximum_angle_deg=max((abs(math.degrees(r["roll_rad"])) for r in valid), default=None),
                maximum_face_displacement_mm=max((r["distance_mm"] for r in valid), default=None),
                maximum_length_error_m=max((r["length_error_m"] for r in valid), default=None),
                maximum_residual=max((r["residual"] for r in valid), default=None))


def report():
    plan = json.loads(PLAN.read_bytes())
    offsets = json.loads(rel.lat.PLAN.read_bytes())["offsets_mm"]
    rows, intersections = [], []
    mirror_error = centre_error = 0.
    for index, c, p, e, rise in rel.lat.poses():
        grid = {d: solve(plan, c, p, e, rise, d/1000) for d in offsets}
        centre_error = max(centre_error, rel.lat.compare_centre(grid[0], c, p, e, rise))
        for d, r in grid.items():
            other = grid[-d]
            if r["valid"] and other["valid"]:
                diff = float(max(abs(r["loads"]-other["loads"][rel.lat.MIRROR])))
                mirror_error = max(mirror_error, diff)
                if (diff > 1e-7 or abs(r["face_x_mm"]+other["face_x_mm"]) > 1e-7
                        or abs(r["face_y_mm"]-other["face_y_mm"]) > 1e-7
                        or abs(r["roll_rad"]+other["roll_rad"]) > 1e-10
                        or abs(r["pitch_rad"]-other["pitch_rad"]) > 1e-10):
                    raise ValueError("Mirror disagreement")
            if d:
                old = rel.solve(c, p, e, rise, d/1000)
                if not old["feasible"]:
                    raise ValueError("Sliding-point baseline changed")
                intersections.append(interference(plan, old["pitch_rad"]))
            rows.append({k:v for k,v in dict(**r, equipment_kg=e, pose_index=index,
                                             offset_mm=d).items() if k != "loads"})
    original = rel.PLAN.with_name("summary.json")
    files = [PLAN, Path(__file__).resolve(), original,
             *(ROOT / f for f in json.loads(original.read_bytes())["hashes"])]
    return dict(scope=plan["scope"],
                hashes={f.relative_to(ROOT).as_posix():sha256(f.read_bytes()).hexdigest() for f in files},
                max_centre_error_N=centre_error, max_mirror_error_N=mirror_error,
                by_offset=[dict(offset_mm=d, **aggregate([r for r in rows if r["offset_mm"]==d]))
                           for d in offsets],
                off_centre=aggregate([r for r in rows if r["offset_mm"]]),
                flat_on_flat_replay=dict(cases=len(intersections),
                                         penetrations_above_1e_9_m=sum(x>1e-6 for x in intersections),
                                         maximum_mm=max(intersections)),
                largest_slide=max((r for r in rows if r["feasible"]),
                                  key=lambda r:r["distance_mm"], default=None),
                failures=[r for r in rows if not r["feasible"]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = report()
    text = json.dumps(result, indent=2, allow_nan=False)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text+"\n")
    print(result["off_centre"], result["flat_on_flat_replay"])

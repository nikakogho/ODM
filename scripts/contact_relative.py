"""Constrained potential and independent 3D balance on an ideal sliding plane."""
from hashlib import sha256
import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import root

from scripts import contact_lateral as lat
from scripts.contact_fixture_design import ROOT, reconstruct, unit

PLAN = ROOT / "work/contact-relative-v1/protocol.json"
PAIRS = ("seat", "upper")
G = np.array([0., 1., 0.])
Z = np.array([0., 0., 1.])


def rotations(phi, beta):
    c, s = math.cos(phi), math.sin(phi)
    u, v = math.cos(beta), math.sin(beta)
    return (np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]),
            np.array([[1, 0, 0], [0, u, -v], [0, v, u]]))


def mid(c, rise, phi):
    """Taut XY circles on the branch below the fixed endpoints."""
    A, s = c["anchor_half_width_m"], c["eye_half_width_m"]
    h = c["anchor_y_m"]-c["eye_y_m"]-rise
    L2 = (A-s)**2 + h*h
    a, b = A-s*math.cos(phi), s*math.sin(phi)
    Q = a*a+b*b
    k = math.sqrt(L2/Q-1)
    dk = -L2*A*b/(k*Q**2)
    return np.array([-k*b, c["anchor_y_m"]-k*a, c["eye_z_m"]]), -dk*a-k*b


def stationarity(v, c, p, e, rise, d):
    """Four equations for two strap constraints and two potential derivatives."""
    phi, q, y, beta = v
    _, height_rate = mid(c, rise, phi)
    co, si = math.cos(beta), math.sin(beta)
    _, by, bz = c["back_contact_m"]

    def turn(point):
        dy, dz = point[1]-by, point[2]-bz
        return dy*co-dz*si, dy*si+dz*co

    constraints, jac = [], []
    for pair in PAIRS:
        a, b = c[pair+"_person_m"], c[pair+"_equipment_m"]
        dy, dz = turn(a)
        Y, W = by+y+dy-b[1], bz+dz-b[2]
        constraints.append((q*q+Y*Y+W*W-(a[1]-b[1])**2-(a[2]-b[2])**2)/2)
        jac.append([Y, -Y*dz+W*dy])
    # Implicit derivatives at fixed length, on the local regular branch.
    yq, betaq = np.linalg.solve(jac, [-q, -q])
    cy, cz = turn(c["person_com_m"])
    moment = p*(by+y+cy-c["eye_y_m"]) + e*(c["equipment_com_m"][1]-c["eye_y_m"])
    droll = (p+e)*height_rate + p*(q+d)*math.cos(phi) - moment*math.sin(phi)
    dq = math.sin(phi) + math.cos(phi)*(yq-cz*betaq)
    return np.array([*constraints, droll/(p+e), dq])


def pose(v, c, p, e, rise, d):
    phi, q, y, beta = v
    R, P = rotations(phi, beta)
    origin, _ = mid(c, rise, phi)
    eye = np.array([0., c["eye_y_m"], c["eye_z_m"]])
    back = np.array(c["back_contact_m"])
    slide = np.array([q, y, 0.])

    def carrier(point):
        return origin + R @ (point-eye)

    def surrogate(point):
        return carrier(back + slide + P @ (point-back))

    centres = {"person": surrogate(np.array(c["person_com_m"])+[d, 0., 0.]),
               "equipment": carrier(np.array(c["equipment_com_m"]))}
    branches, errors = [], []
    for sign in lat.SIGNS:
        local = eye+[sign*c["eye_half_width_m"], 0, 0]
        fixed = np.array([sign*c["anchor_half_width_m"], c["anchor_y_m"], c["anchor_z_m"]])
        a = carrier(local)
        errors.append(math.dist(a, fixed)-math.dist(local+rise*G, fixed))
        branches.append([("equipment", a, unit(fixed-a))])
    for pair in PAIRS:
        for sign in lat.SIGNS:
            off = np.array([sign*c["strap_half_width_m"], 0., 0.])
            u, w = (off+c[pair+"_"+body+"_m"] for body in centres)
            a, b = surrogate(u), carrier(w)
            errors.append(math.dist(a, b)-math.dist(u, w))
            direction = unit(b-a)
            branches.append([("person", a, direction), ("equipment", b, -direction)])
    a = surrogate(back)
    if abs(a[2]-back[2]) > 1e-12:
        raise ValueError("Back plane mismatch")
    branches.append([("person", a, Z), ("equipment", a, -Z)])
    for row in c["roller_rows_y_m"]:
        for sign in lat.SIGNS:
            point = carrier(np.array([sign*c["roller_half_width_m"], row, c["wall_z_m"]]))
            if abs(point[2]-c["wall_z_m"]) > 1e-12:
                raise ValueError("Wall mismatch")
            branches.append([("equipment", point, -Z)])
    potential = c["gravity_m_s2"] * (p*centres["person"][1]+e*centres["equipment"][1])
    return centres, branches, errors, potential


def balance(c, p, e, centres, branches):
    A, b = np.zeros((12, 11)), np.zeros(12)
    forces = []
    for i, (body, kg) in enumerate(zip(centres, (p, e))):
        b[6*i+1] = kg*c["gravity_m_s2"]
        forces.append(dict(body=body, point_m=centres[body], force_N=-G*b[6*i+1]))
    for j, branch in enumerate(branches):
        for body, location, u in branch:
            i = 0 if body == "person" else 6
            A[i:i+3, j] = u
            A[i+3:i+6, j] = np.cross(location-centres[body], u)
    x, _, rank, _ = np.linalg.lstsq(A, b, rcond=None)
    if rank != 10 or max(abs(A[:, -4:] @ [1, -1, -1, 1])) > 1e-12:
        raise ValueError("Unexpected null modes")
    x[-4:] = lat.split(x).ravel()
    forces.extend(dict(body=body, point_m=point, force_N=u*magnitude)
                  for magnitude, branch in zip(x, branches) for body, point, u in branch)
    explicit = np.array(list(reconstruct(forces, centres).values())).ravel()
    if max(abs(A@x-b-explicit)) >= 1e-9:
        raise ValueError("Force reconstruction mismatch")
    return x, max(abs(explicit))


def solve(c, p, e, rise, d):
    args = c, p, e, rise, d
    result = root(stationarity, np.zeros(4), args=args, method="hybr", tol=1e-11)
    v = result.x
    centres, branches, errors, energy = pose(v, *args)
    x, residual = balance(c, p, e, centres, branches)
    share = min(sum(x[7:9]), sum(x[9:]))/sum(x[7:])
    limits = c["residual_tolerance"]
    length_error = max(map(abs, errors))
    valid = bool(np.all(np.isfinite(v)) and max(abs(result.fun)) < 1e-10 and
                 length_error < 1e-9 and residual < limits)
    return dict(valid=valid, feasible=bool(valid and min(x)>=-limits and share>=c["minimum_row_share"]),
                loads=x, residual=float(residual), length_error_m=length_error, energy_J=float(energy),
                row_share=float(share), roll_rad=float(v[0]), slide_x_mm=float(v[1]*1000),
                slide_y_mm=float(v[2]*1000), pitch_rad=float(v[3]), slide_mm=1000*math.hypot(*v[1:3]))


def aggregate(rows):
    good = [r for r in rows if r["valid"]]
    return dict(cases=len(rows), numerical_failures=len(rows)-len(good),
                feasible=sum(r["feasible"] for r in good),
                negative=sum(1 for r in good if min(r["loads"]) < -1e-7),
                min_row_share=min((r["row_share"] for r in good), default=None),
                max_slide_mm=max((r["slide_mm"] for r in good), default=None),
                max_abs_roll_deg=max((abs(math.degrees(r["roll_rad"])) for r in good), default=None),
                max_length_error_m=max((r["length_error_m"] for r in good), default=None),
                max_residual=max((r["residual"] for r in good), default=None))


def report():
    plan = json.loads(PLAN.read_bytes())
    offsets = json.loads(lat.PLAN.read_bytes())["offsets_mm"]
    rows, centre_error, mirror_error = [], 0., 0.
    for index, c, p, e, rise in lat.poses():
        grid = {d: solve(c, p, e, rise, d/1000) for d in offsets}
        centre_error = max(centre_error, lat.compare_centre(grid[0], c, p, e, rise))
        for d, r in grid.items():
            m = grid[-d]
            mirrored = max(abs(r["loads"]-m["loads"][lat.MIRROR]))
            if r["valid"] and m["valid"]:
                mirror_error = max(mirror_error, float(mirrored))
                if (mirrored > 1e-7 or abs(r["roll_rad"]+m["roll_rad"]) > 1e-10
                        or abs(r["pitch_rad"]-m["pitch_rad"]) > 1e-10
                        or abs(r["slide_x_mm"]+m["slide_x_mm"]) > 1e-7
                        or abs(r["slide_y_mm"]-m["slide_y_mm"]) > 1e-7):
                    raise ValueError("Mirror disagreement")
            rows.append(dict(**r, equipment_kg=e, pose_index=index, offset_mm=d))
    files = [PLAN, lat.PLAN, lat.LAYOUTS, lat.CONFIG, lat.mass.PROTOCOL, Path(__file__).resolve(),
             ROOT/"scripts/contact_lateral.py", ROOT/"scripts/contact_mass.py",
             ROOT/"scripts/contact_fixture_design.py"]
    def example(r):
        return {k: v for k, v in r.items() if k not in ("loads", "energy_J")}
    off = [r for r in rows if r["offset_mm"]]
    witnesses = [r for r in off if r["feasible"]]
    return dict(scope=plan["scope"], hashes={f.relative_to(ROOT).as_posix(): sha256(f.read_bytes()).hexdigest()
                                            for f in files},
                max_centre_error_N=centre_error, max_mirror_error_N=mirror_error,
                by_offset=[dict(offset_mm=d, **aggregate([r for r in rows if r["offset_mm"]==d]))
                           for d in offsets], off_centre=aggregate(off),
                by_mass=[dict(equipment_kg=e, **aggregate([r for r in off if r["equipment_kg"]==e]))
                         for e in sorted({r["equipment_kg"] for r in off})],
                largest_slide=example(max(witnesses, key=lambda r:r["slide_mm"])) if witnesses else None,
                largest_roll=example(max(witnesses, key=lambda r:abs(r["roll_rad"]))) if witnesses else None,
                failures=[example(r) for r in rows if not r["feasible"]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = report()
    text = json.dumps(result, indent=2, allow_nan=False)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text+"\n")
    print(result["off_centre"])

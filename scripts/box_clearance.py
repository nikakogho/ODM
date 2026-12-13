"""Finite segments against the nominal ballast solid in the contact-face replay."""
import argparse
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

from scripts import contact_face as face

ROOT = face.ROOT
PLAN = ROOT / "work/box-clearance-v1/protocol.json"
GROUPS = ("lines", "paths", "straps")


def nearest(segment, lo, hi):
    """Minimise the piecewise quadratic distance squared in the box frame."""
    a, b = segment
    v = b - a
    cuts = {0., 1.}
    for i in range(3):
        if v[i] != 0:
            for bound in (lo[i], hi[i]):
                t = float((bound - a[i]) / v[i])
                if 0 < t < 1:
                    cuts.add(t)
    knots = sorted(cuts)
    for start, end in zip(knots, knots[1:]):
        mid = a + (.5 * (start + end)) * v
        active = (mid < lo) | (mid > hi)
        weights = v * active
        denom = weights @ weights
        if denom > 0:
            t = float(weights @ (np.clip(mid, lo, hi) - a) / denom)
            if start < t < end:
                cuts.add(t)

    def candidate(t):
        x = a + t*v
        y = np.clip(x, lo, hi)
        return math.dist(x, y), t, x, y

    return min(map(candidate, cuts), key=lambda result: result[:2])


def separation(segment, vertices, point, box):
    """Projection onto any unit axis bounds the true distance from below."""
    axis = point - box
    length = math.hypot(*axis)
    if not length:
        return 0.
    axis /= length
    return max(0., float(min(segment @ axis) - max(vertices @ axis)))


def geometry(c, p, e, rise, d, solution, rear_z):
    phi, beta = solution["roll_rad"], solution["pitch_rad"]
    local = np.array([solution["face_x_mm"], solution["face_y_mm"], 0.]) / 1000
    v = [phi, -local[0], -local[1], beta]
    centres, branches, _ = face.model(v, c, p, e, rise, d/1000)
    R, P = face.rel.rotations(phi, beta)
    rotation = R @ P
    back = np.array(c["back_contact_m"])
    # Recover the box origin from the perturbed mass centre, independently
    # of the prescribed contact coordinates. A COM offset never shifts a face.
    origin = centres["person"] - rotation @ (np.array(c["person_com_m"]) + [d/1000, 0, 0] - back)
    error = math.dist(origin + rotation @ local, branches[6][0][1])
    if not d:
        error = max(error, math.dist(origin, back + rise*face.rel.G),
                    float(np.max(abs(rotation - np.eye(3)))))
    lines, paths, straps = [], [], []
    for sign, branch in zip(face.rel.lat.SIGNS, branches[:2], strict=True):
        anchor = [sign*c["anchor_half_width_m"], c["anchor_y_m"], c["anchor_z_m"]]
        lines.append(np.array([branch[0][1], anchor]))
    for branch in branches[-4:]:
        wall = branch[0][1]
        paths.append(np.array([[wall[0], wall[1], rear_z], wall]))
    for k, branch in enumerate(branches[2:6]):
        pair = face.rel.PAIRS[k//2]
        side = face.rel.lat.SIGNS[k % 2]*c["strap_half_width_m"]
        nominal = np.array(c[pair + "_person_m"]) + [side, 0, 0]
        error = max(error, math.dist(origin + rotation @ (nominal-back), branch[0][1]))
        straps.append(np.array([branch[0][1], branch[1][1]]))
    return origin, rotation, dict(lines=lines, paths=paths, straps=straps), error


def numerical_error(segment, lo, hi, distance):
    # Scalar bounded search, no enumeration of face crossings.
    def objective(t):
        xyz = (1-t)*segment[0] + t*segment[1]
        return math.hypot(*(max(low-v, 0., v-high) for v, low, high in zip(xyz, lo, hi)))
    result = minimize_scalar(objective, bounds=(0, 1), method="bounded", options={"xatol": 1e-13})
    if not result.success:
        raise ValueError("Numerical distance check failed")
    return abs(min(objective(0.), objective(1.), result.fun)-distance)


def report():
    plan = json.loads(PLAN.read_bytes())
    prior = json.loads(face.PLAN.with_name("summary.json").read_bytes())
    hashes = {**plan["inputs"], **prior["hashes"]}
    for name, digest in hashes.items():
        if sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Changed source: {name}")
    for path in (PLAN, Path(__file__).resolve()):
        hashes[path.relative_to(ROOT).as_posix()] = sha256(path.read_bytes()).hexdigest()
    fp = json.loads(face.PLAN.read_bytes())
    offsets = json.loads(face.rel.lat.PLAN.read_bytes())["offsets_mm"]
    rear_z = json.loads(face.rel.lat.CONFIG.read_bytes())["equipment_com_m"][2]
    lo, hi = np.array(plan["box_min_m"]), np.array(plan["box_max_m"])
    if [lo[0], hi[0]] != fp["face_x_m"] or [lo[1], hi[1]] != fp["face_y_m"]:
        raise ValueError("Face bounds changed")
    corners = np.array(list(product(*zip(lo, hi))))
    tol = plan["tolerance_m"]
    groups = {name: dict(cases=0, **{key: dict(segments=0, touch_or_intersect=0,
              min_mm=math.inf) for key in GROUPS}) for name in ("centred", "displaced")}
    minima = {}
    seen = set()
    registration = dual = reflection = 0.
    for idx, c, p, e, rise in face.rel.lat.poses():
        if (idx, e) in seen:
            raise ValueError("Repeated pose")
        seen.add((idx, e))
        grid = {}
        for d in offsets:
            result = face.solve(fp, c, p, e, rise, d/1000)
            if not result["feasible"]:
                raise ValueError(f"Face solution lost at {(idx, e, d)}")
            origin, rotation, paths, error = geometry(c, p, e, rise, d, result, rear_z)
            registration = max(registration, error)
            vertices = origin + corners @ rotation.T
            name = "displaced" if d else "centred"
            group = groups[name]
            group["cases"] += 1
            grid[d] = {}
            for key, segments in paths.items():
                stats = group[key]
                for k, world in enumerate(segments):
                    local = (world-origin) @ rotation
                    dist, t, _, box = nearest(local, lo, hi)
                    a = (1-t)*world[0] + t*world[1]
                    b = origin + rotation @ box
                    bound = separation(world, vertices, a, b)
                    dual = max(dual, abs(dist-bound), abs(math.dist(a, b)-dist))
                    grid[d][key, k] = dist
                    stats["segments"] += 1
                    stats["touch_or_intersect"] += int(dist <= tol)
                    if 1000*dist < stats["min_mm"]:
                        minima[name, key] = (local, dist)
                        stats["min_mm"] = 1000*dist
                        stats["witness"] = dict(equipment_kg=e, pose_index=idx, offset_mm=d,
                            segment=k, t=t, segment_xyz_m=a.tolist(), box_xyz_m=b.tolist())
        for d, pairs in grid.items():
            for (key, k), dist in pairs.items():
                reflection = max(reflection, abs(dist-grid[-d][key, k ^ 1]))
    numerical = max(numerical_error(local, lo, hi, dist) for local, dist in minima.values())
    if (groups["centred"]["cases"] != 432 or groups["displaced"]["cases"] != 1728
            or len(minima) != 6 or max(dual, reflection, registration) > tol or numerical > 1e-8):
        raise ValueError(f"Replay check failed: {dual}, {reflection}, {registration}, {numerical}")
    return dict(scope=plan["scope"], hashes=hashes, box_min_m=lo.tolist(), box_max_m=hi.tolist(),
                tolerance_m=tol, **groups,
                checks=dict(max_registration_error_m=registration, max_mirror_error_m=reflection,
                            max_certificate_error_m=dual, max_numerical_error_m=numerical))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Supply a fresh output filename")
    result = report()
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
    print(result["checks"])

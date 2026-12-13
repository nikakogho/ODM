"""Replay frozen relative-motion statics against hypothetical finite side paths."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

from scripts import contact_clearance as clear
from scripts import contact_relative as rel

ROOT = clear.ROOT
BASE = "work/contact-clearance-v1/summary.json"
RELATIVE = "work/contact-relative-v1/summary.json"


def sources():
    hashes = {}
    records = []
    for name in (BASE, RELATIVE):
        raw = (ROOT / name).read_bytes()
        hashes[name] = sha256(raw).hexdigest()
        record = json.loads(raw)
        for key, expected in record["hashes"].items():
            if sha256((ROOT / key).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Changed input: {key}")
            hashes[key] = expected
        records.append(record)
    script = Path(__file__).resolve()
    hashes[script.relative_to(ROOT).as_posix()] = sha256(script.read_bytes()).hexdigest()
    return *records, hashes


def geometry(c, p, e, rise, offset_mm, solution, rear_z):
    """Use actual support and wall locations from the relative solver's branch list."""
    v = (solution["roll_rad"], solution["slide_x_mm"]/1000,
         solution["slide_y_mm"]/1000, solution["pitch_rad"])
    _, branches, errors, _ = rel.pose(v, c, p, e, rise, offset_mm/1000)
    if max(map(abs, errors)) >= 1e-9 or not solution["feasible"]:
        raise ValueError("Unexpected failure in the frozen grid")
    lines = []
    for sign, branch in zip(rel.lat.SIGNS, branches[:2], strict=True):
        fixed = [sign*c["anchor_half_width_m"], c["anchor_y_m"], c["anchor_z_m"]]
        lines.append([branch[0][1].tolist(), fixed])
    routes = []
    for branch in branches[-4:]:
        wall = branch[0][1].tolist()
        routes.append([[*wall[:2], rear_z], wall])
    return lines, routes


def measure(lines, routes, tol):
    pairs = {}
    for i, line in enumerate(lines):
        xy = [pt[:2] for pt in line]
        for j, route in enumerate(routes):
            t = clear.project(route[1][:2], xy)
            projected = clear.along(line, t)
            if not route[0][2] <= projected[2] <= route[1][2]:
                raise ValueError("Projected point outside finite path")
            for key in ("point", "proxy"):
                hit = clear.nearest(line, route, point_only=key == "point")
                if key == "proxy":
                    check = math.dist(projected[:2], route[1][:2])
                    if abs(check - hit["distance_m"]) > tol:
                        raise ValueError("Independent XY projection mismatch")
                pairs[key, i, j] = dict(line=i, route=j, **hit)
    return pairs


def minimums(pairs):
    return {k: min((v for (key, _, _), v in pairs.items() if key == k),
                   key=lambda hit: hit["distance_m"]) for k in ("point", "proxy")}


def mirror_error(a, b):
    return max(abs(hit["distance_m"] - b[k, 1-i, j ^ 1]["distance_m"])
               for (k, i, j), hit in a.items())


def stats(rows, plan):
    """Pair with the same centred case for each mass perturbation."""
    radii = plan["hypothetical_combined_radii_mm"]
    gap = plan["historical_gap_mm"]
    changes = []
    for radius in radii:
        old = [row["baseline_m"]*1000 < radius + gap for row in rows]
        new = [row["proxy"]["distance_m"]*1000 < radius + gap for row in rows]
        changes.append(dict(**clear.counts(rows, radius, gap),
                            matched_centred_shortfalls=sum(old),
                            newly_short=sum(not x and y for x, y in zip(old, new)),
                            no_longer_short=sum(x and not y for x, y in zip(old, new))))
    return dict(cases=len(rows), by_radius=changes,
                minimum_point_mm=1000*min(r["point"]["distance_m"] for r in rows),
                minimum_proxy_mm=1000*min(r["proxy"]["distance_m"] for r in rows),
                max_loss_mm=1000*max(r["baseline_m"]-r["proxy"]["distance_m"] for r in rows))


def report():
    base, relative, hashes = sources()
    plan = json.loads(clear.PLAN.read_bytes())
    tol = plan["numeric_tolerance_m"]
    offsets = json.loads(rel.lat.PLAN.read_bytes())["offsets_mm"]
    rear_z = base["config"]["equipment_com_m"][2]
    reference = {(layout["equipment_kg"], idx): scene for layout in base["by_mass"]
                 for scene in layout["scenes"] for idx in scene["pose_indices"]}
    centred, displaced, representatives = [], [], {}
    centre_error = reflected_error = 0.
    seen = set()
    for index, c, p, e, rise in rel.lat.poses():
        old = reference[e, index]
        if (e, index) in seen:
            raise ValueError("Duplicate pose")
        seen.add((e, index))
        grid = {}
        for d in offsets:
            sol = rel.solve(c, p, e, rise, d/1000)
            lines, routes = geometry(c, p, e, rise, d, sol, rear_z)
            grid[d] = measure(lines, routes, tol)
            row = dict(equipment_kg=e, pose_index=index, offset_mm=d,
                       roll_rad=sol["roll_rad"], baseline_m=old["proxy"]["distance_m"],
                       **minimums(grid[d]))
            if d:
                displaced.append(row)
                key = (e, old["height_m"], rise)
                # The displayed off-centre case minimises path distance in
                # this cell. Keep its own wall-point distance for comparison.
                previous = representatives.get(key)
                if previous is None or row["proxy"]["distance_m"] < previous["proxy"]["distance_m"]-tol:
                    representatives[key] = dict(**row, lines=lines, routes=routes,
                                                rise_m=rise, height_m=old["height_m"], surrogate_kg=p)
            else:
                for expected, actual in ((old["lines"], lines), (old["routes"], routes)):
                    for ab, xy in zip(expected, actual, strict=True):
                        for a, x in zip(ab, xy, strict=True):
                            centre_error = max(centre_error, math.dist(a, x))
                for k in ("point", "proxy"):
                    centre_error = max(centre_error, abs(old[k]["distance_m"]-row[k]["distance_m"]))
                centred.append(row)
        for d in offsets:
            reflected_error = max(reflected_error, mirror_error(grid[d], grid[-d]))
    if (seen != set(reference) or len(centred) != 432 or len(displaced) != 1728
            or len(displaced) != relative["off_centre"]["feasible"]
            or max(centre_error, reflected_error) > tol):
        raise ValueError("Replay, centred or mirror check failed")
    if [clear.counts(centred, r, plan["historical_gap_mm"])
            for r in plan["hypothetical_combined_radii_mm"]] != base["stats"]["by_case"]:
        raise ValueError("Centred threshold counts differ")
    return dict(scope=__doc__, hashes=hashes, rear_z_m=rear_z,
                historical_gap_mm=plan["historical_gap_mm"], numeric_tolerance_m=tol,
                max_centre_error_m=centre_error, max_mirror_error_m=reflected_error,
                centred=stats(centred, plan), displaced=stats(displaced, plan),
                viewer_scenes=list(representatives.values()),
                by_offset=[dict(offset_mm=d, **stats([r for r in displaced if r["offset_mm"] == d], plan))
                           for d in offsets if d],
                by_mass=[dict(equipment_kg=e, **stats([r for r in displaced if r["equipment_kg"] == e], plan))
                         for e in sorted({r["equipment_kg"] for r in displaced})],
                closest=min(displaced, key=lambda r: r["proxy"]["distance_m"]),
                largest_loss=max(displaced, key=lambda r: r["baseline_m"]-r["proxy"]["distance_m"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Supply a fresh output filename")
    result = report()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(result["displaced"], indent=2))

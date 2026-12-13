"""Static distances to ideal wall points and explicitly hypothetical side routes."""
import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / 'work/contact-clearance-v1/protocol.json'


def sub(a, b):
    return [x-y for x, y in zip(a, b, strict=True)]


def dot(a, b):
    return math.fsum(x*y for x, y in zip(a, b, strict=True))


def along(segment, t):
    a, b = segment
    return [x+t*(y-x) for x, y in zip(a, b, strict=True)]


def project(point, segment):
    a, b = segment
    direction = sub(b, a)
    norm2 = dot(direction, direction)
    if not norm2:
        return 0.
    return min(1., max(0., dot(sub(point, a), direction)/norm2))


def nearest(line, route, point_only=False):
    """Minimise the distance on the closed parameter square, or at route_t=1."""
    def pair(t, u):
        x, y = along(line, t), along(route, u)
        return dict(line_t=t, route_t=u, distance_m=math.dist(x, y),
                    line_xyz=x, route_xyz=y)

    if point_only:
        return pair(project(route[1], line), 1.)
    candidates = [pair(t, project(x, route)) for t, x in enumerate(line)]
    candidates += [pair(project(y, line), u) for u, y in enumerate(route)]
    a, b, w = sub(line[1], line[0]), sub(route[1], route[0]), sub(line[0], route[0])
    aa, ab, bb, aw, bw = dot(a, a), dot(a, b), dot(b, b), dot(a, w), dot(b, w)
    det = aa*bb - ab*ab
    if det > 0:
        t, u = (ab*bw-bb*aw)/det, (aa*bw-ab*aw)/det
        if 0 <= t <= 1 and 0 <= u <= 1:
            candidates.append(pair(t, u))
    return min(candidates, key=lambda r: r['distance_m'])


def scene(c, shift, rise, height, indices, tol):
    signs = (-1, 1)
    lines = [[[s*c['eye_half_width_m'], c['eye_y_m']+rise, c['eye_z_m']],
              [s*c['anchor_half_width_m'], height, c['anchor_z_m']]] for s in signs]
    low, high = c['roller_rows_y_m']
    row_y = [v+shift*(high-low)+rise for v in (low, high)]
    routes = [[[s*c['roller_half_width_m'], y, z]
               for z in (c['equipment_com_m'][2], c['wall_z_m'])]
              for y in row_y for s in signs]
    result = dict(rise_m=rise, height_m=height, pose_indices=indices, lines=lines, routes=routes)
    for key in ('point', 'proxy'):
        pairs = {}
        for i, line in enumerate(lines):
            for j, route in enumerate(routes):
                pair = nearest(line, route, key == 'point')
                if key == 'proxy':
                    # Constant X,Y along the proxy. Project in XY and check that
                    # this lower bound is attained inside the finite Z interval.
                    xy = [v[:2] for v in line]
                    target = route[1][:2]
                    t = project(target, xy)
                    dist = math.dist(along(xy, t), target)
                    if not (route[0][2] <= along(line, t)[2] <= route[1][2]
                            and abs(pair['distance_m'] - dist) <= tol):
                        raise ValueError('XY projection check failed')
                pairs[i, j] = dict(line=i, route=j, **pair)
        for (i, j), pair in pairs.items():
            mirror = pairs[1-i, j ^ 1]
            if abs(pair['distance_m'] - mirror['distance_m']) > tol:
                raise ValueError('Mirror check failed')
        result[key] = min(pairs.values(), key=lambda p: p['distance_m'])
    if result['point']['distance_m'] + tol < result['proxy']['distance_m']:
        raise ValueError('Wall endpoint is part of the proxy')
    return result


def counts(scenes, radius, gap):
    def count(key, limit, inclusive):
        distances = [s[key]['distance_m']*1000 for s in scenes]
        return sum(d <= limit if inclusive else d < limit for d in distances)

    point = count('point', radius, True)
    proxy = count('proxy', radius, True)
    point_short = count('point', radius+gap, False)
    proxy_short = count('proxy', radius+gap, False)
    return dict(combined_radius_mm=radius, point_overlap_or_touch=point,
                proxy_overlap_or_touch=proxy, overlap_missed=proxy-point,
                point_gap_shortfall=point_short, proxy_gap_shortfall=proxy_short,
                shortfall_missed=proxy_short-point_short)


def stats(scenes, plan):
    repeated = [s for s in scenes for _ in s['pose_indices']]
    radii, gap = plan['hypothetical_combined_radii_mm'], plan['historical_gap_mm']
    return dict(unique_scenes=len(scenes), cases=len(repeated),
                minimum_point_m=min(s['point']['distance_m'] for s in scenes),
                minimum_proxy_m=min(s['proxy']['distance_m'] for s in scenes),
                separated=all(s['proxy']['distance_m'] > plan['numeric_tolerance_m'] for s in scenes),
                by_scene=[counts(scenes, r, gap) for r in radii],
                by_case=[counts(repeated, r, gap) for r in radii])


def report():
    plan = json.loads(PLAN.read_bytes())
    data = {}
    for name, digest in plan['inputs'].items():
        raw = (ROOT / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f'Frozen input changed: {name}')
        data[name] = json.loads(raw)
    c = data['simulation/configs/contact-fixture-v1.json']
    poses = data['work/contact-mass-v1/summary.json']['poses']
    layouts = data['work/contact-centre-v1/summary.json']['by_mass']
    groups = {}
    for i, p in enumerate(poses):
        groups.setdefault((p['rise_m'], p['height_m']), []).append(i)
    if (len(poses), len(groups), len(layouts)) != (54, 9, 8):
        raise ValueError('Incomplete case set')
    by_mass = []
    for layout in layouts:
        shift = layout['shift_in_row_spans']
        scenes = [scene(c, shift, rise, h, ids, plan['numeric_tolerance_m'])
                  for (rise, h), ids in groups.items()]
        by_mass.append(dict(equipment_kg=layout['equipment_kg'], shift_in_row_spans=shift,
                            scenes=scenes, stats=stats(scenes, plan)))
    all_scenes = [s for layout in by_mass for s in layout['scenes']]
    hashes = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in (PLAN, Path(__file__).resolve())}
    return dict(scope=plan['scope'], axes=plan['axes'], objects=plan['objects'],
                config=c, poses=poses, historical_gap_mm=plan['historical_gap_mm'],
                hypothetical_combined_radii_mm=plan['hypothetical_combined_radii_mm'],
                by_mass=by_mass, stats=stats(all_scenes, plan), hashes={**plan['inputs'], **hashes})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write('\n')
    print(json.dumps(result['stats'], indent=2))

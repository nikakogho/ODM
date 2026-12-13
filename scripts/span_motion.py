"""Nine E04 integrations with a shared pair and archived rigid adjustments."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from functools import partial
from hashlib import sha256
import json
import math
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import contact_span as span

rows, V = span.rows, span.V
baseline, screen = rows.baseline, rows.screen
ROOT = rows.ROOT
PROTOCOL = ROOT/'work/span-motion-v1/protocol.json'
PLAN = json.loads(PROTOCOL.read_bytes())
LIMITS = PLAN['limits']
EVALUATE = rows.evaluate_rows


def world_points(kin, tips):
    return [V.add(kin['pl'], V.rotate(kin['ql'], tip)) for tip in tips]


def register(s, kin, _reference, _heights, *, pair, setting):
    """Replace the old calibration. Neither target loads nor offsets enter the pose."""
    angle, dz = setting['angle_rad'], setting['translation_m']
    tips = tuple(span.posed(kin, pair, angle, dz))
    points = world_points(kin, tips)
    depths = [p[2]-s.wall_plane_z_m for p in points]
    _, loads, _ = EVALUATE(s, kin, tips)
    if min(depths) <= 0 or not 0 < min(loads) <= max(loads) < s.wall_capacity_n/2:
        raise ValueError('Unloaded or saturated initial row')
    length = math.dist(*pair)
    return tips, dict(initial_y_m=[p[1] for p in points], initial_normals_N=loads,
                      initial_compressions_m=depths, angle_rad=angle, translation_m=dz,
                      reference_span_m=length, span_evaluations=0,
                      maximum_span_error_m=abs(math.dist(*tips)-length),
                      minimum_vertical_separation_m=points[1][1]-points[0][1])


class SharedWorld(rows.RowWorld):
    def __init__(self, *args, pair, setting, **kwargs):
        with patch.object(rows, 'calibrate', partial(register, pair=pair, setting=setting)):
            super().__init__(*args, **kwargs)

    @contextmanager
    def _boundary(self):
        # Hook only this trajectory's isolated process. Keep RowWorld.contact intact.
        with super()._boundary():
            if self.tips is None:
                yield
            else:
                with patch.object(rows, 'evaluate_rows', self.observe):
                    yield

    def observe(self, s, kin, tips):
        result = EVALUATE(s, kin, tips)
        a = self.audit
        lo, hi = world_points(kin, tips)
        a['span_evaluations'] += 1
        a['maximum_span_error_m'] = max(a['maximum_span_error_m'],
                                        abs(math.dist(lo, hi)-a['reference_span_m']))
        a['minimum_vertical_separation_m'] = min(a['minimum_vertical_separation_m'], hi[1]-lo[1])
        return result


def run_case(job):
    kg, dt, pair, setting, traces = job
    ref = json.loads((ROOT/'simulation/scenarios/e02_supported_reference.json').read_bytes())
    equipment = math.fsum(r['mass_kg'] for r in json.loads(screen.PACKAGE.read_bytes())['components'])
    cfg = screen.config_for(ref, 'original', float(kg), equipment)
    p = screen.inputs.p
    d, x, eyes, _ = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))
    world = partial(SharedWorld, pair=pair, setting=setting)
    raw = screen.run_case(d, x, eyes, cfg, cfg['name']+'-none', 'none', None, dt, world_class=world)
    name = f'{kg}kg-{dt*1000:g}ms.json'
    with (traces/name).open('x', encoding='utf-8') as fp:
        json.dump(raw, fp, allow_nan=False)
    print(name, raw['elapsed_s'], raw['failure'], raw.get('summary', {}).get('fault_code'), flush=True)
    return dict(baseline.compact(raw), frames_hash=baseline.digest(raw['frames']), trace_file=name)


def checked_sources():
    hashes, prior = rows.checked_sources()
    ref, settings = (ROOT/PLAN[k] for k in ('reference', 'settings'))
    saved = json.loads(ref.read_bytes())
    if saved['hashes'] != hashes or not saved['retain_for_modelling'] or not saved['sources_unchanged']:
        raise ValueError('Two-row comparison changed or rejected')
    if any(LIMITS[k] != v for k, v in rows.LIMITS.items()):
        raise ValueError('Original checks changed')
    control, = [r for r in saved['rows'] if r['kg'] == 90 and r['dt_s'] == .0005]
    poses = json.loads(settings.read_bytes())
    for name, digest in poses['hashes'].items():
        if sha256((ROOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Changed source '+name)
    masses = list(range(60, 121, 10))
    grid = [[kg, .0005] for kg in masses] + [[60, .00025], [120, .00025]]
    if (PLAN['cases_kg_dt_s'] != grid or [c['kg'] for c in poses['cases']] != masses
            or not all(c['matched'] for c in poses['cases'])):
        raise ValueError('Unmatched starts or changed grid')
    runs = json.loads(span.start.REPLAY.read_bytes())['runs']
    if [r['person_kg'] for r in runs] != masses:
        raise ValueError('Incorrect archive grid')
    active = [baseline.compact(span.start.verified(r['source'], r['sha256'])) for r in runs]
    active.extend(r for r in prior if r['dt_s'] == .00025)
    if [[r['kg'], r['dt_s']] for r in active] != grid:
        raise ValueError('Incorrect active references')
    for path in (ref, settings, PROTOCOL, Path(__file__).resolve()):
        hashes[path.relative_to(ROOT).as_posix()] = sha256(path.read_bytes()).hexdigest()
    return hashes, control, {c['kg']: c for c in poses['cases']}, active


def assess(row, old):
    checks = rows.assess(row, old)
    a = row.get('summary', {}).get('row_audit')
    checks.update(power=bool(a and a['max_power_difference_W'] <= LIMITS['maximum_power_difference_W']),
                  utilization=bool(a and a['maximum_utilization'] <= LIMITS['maximum_utilization']),
                  span=bool(a and a['span_evaluations'] == a['expected_evaluations']
                            and a['maximum_span_error_m'] <= LIMITS['maximum_span_error_m']))
    return checks


def report(traces):
    before, control, poses, active = checked_sources()
    pair = control['summary']['row_audit']['local_tips_m']
    jobs = [(kg, dt, pair, poses[kg], traces) for kg, dt in PLAN['cases_kg_dt_s']]
    traces.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=len(jobs), mp_context=mp.get_context('spawn')) as pool:
        results = list(pool.map(run_case, jobs, timeout=1800))
    for row, old in zip(results, active, strict=True):
        row['checks'] = assess(row, old)
    pairs = [baseline.pair(*(r for r in results if r['kg'] == kg)) for kg in (60, 120)]
    centre, = [r for r in results if r['kg'] == 90]
    repeat = baseline.pair(centre, control)
    repeat['same_trajectory_hash'] = centre['trajectory_hash'] == control['trajectory_hash']
    if centre['execution_completed']:
        tips = centre['summary']['row_audit']['local_tips_m']
        repeat['max_tip_difference_m'] = max(math.dist(t, u) for t, u in zip(tips, pair, strict=True))
    unchanged = before == checked_sources()[0]
    retained = (unchanged and all(all(r['checks'].values()) for r in results)
                and all(p['agreement'] for p in pairs) and repeat['agreement'])
    return dict(scope=PLAN['scope'], hashes=before, sources_unchanged=unchanged,
                rows=results, comparisons=pairs, control_90kg=repeat, retain_for_modelling=retained)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--traces', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.traces.exists():
        parser.error('Fresh paths required')
    data = report(args.traces)
    with args.output.open('x', encoding='utf-8', newline='\n') as fp:
        json.dump(data, fp, indent=2, allow_nan=False)
        fp.write('\n')
    print(data['comparisons'], data['control_90kg'], data['retain_for_modelling'])

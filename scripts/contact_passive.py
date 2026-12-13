"""Isolate wall height feedback in the preattached E04 nominal trajectory."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
import hashlib
import json
import math
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import contact_assisted_screen as screen
from simulation.src.odm_sim import integration_i2_supported_transition_3d as transition

PROTOCOL = screen.ROOT / 'work/contact-passive-v1/protocol.json'
PLAN = json.loads(PROTOCOL.read_bytes())
ORIGINAL = transition._contact_wrenches


def fixed_wrench(wall, com, lower, offset, scenario):
    """Replace just the COM-relative height. Use the original moment convention."""
    if not math.isfinite(offset) or abs(offset) > scenario.wall_half_height_m:
        raise ValueError('Invalid equilibrium contact offset')
    if wall.normal_n == 0:
        return wall
    x, _, z = wall.cop_world_m
    cop = (x, com[1]+offset, z)
    def torque(centre):
        return transition.body3d.cross(transition.body3d.sub(cop, centre), wall.force_n)
    usage = max(wall.normal_n/scenario.wall_capacity_n,
                abs(x-com[0])/scenario.wall_half_width_m,
                abs(offset)/scenario.wall_half_height_m)
    return replace(wall, cop_world_m=cop, torque_about_lower_n_m=torque(lower),
                   moment_about_com_n_m=torque(com), utilization=usage, saturated=usage >= 1.)


class FixedWorld(screen.AuditWorld):
    """Process-local override during runtime only. Initialization stays untouched."""
    def __init__(self, *args, **kwargs):
        self.offset = None
        self.calls = 0
        self.max_error = 0.
        super().__init__(*args, **kwargs)
        wall = self.last_eval.wall
        if wall.normal_n <= 1e-9:
            raise ValueError('Expected a loaded initial wall')
        self.offset = wall.cop_world_m[1] - self.initial_com[1]

    @contextmanager
    def _boundary(self):
        with super()._boundary():
            if self.offset is None:
                yield
            else:
                with patch.object(transition, '_contact_wrenches', self.contact):
                    yield

    def contact(self, s, context, body, force, moment):
        if context.ground_contact_enabled or context.brace_fraction or not context.wall_contact_enabled:
            raise ValueError('Unexpected support regime')
        original = ORIGINAL(s, context, body, force, moment)
        kin = transition.body3d._kinematics(s.i21.a5b.body, body)
        wall = fixed_wrench(original[3], kin['com'], kin['pl'], self.offset, s)
        self.calls += 1
        if wall.normal_n > 1e-9:
            applied = -wall.moment_about_com_n_m[0]/wall.normal_n
            self.max_error = max(self.max_error, abs(applied-self.offset))
        return (*original[:3], wall, *original[4:])

    def result(self):
        r = super().result()
        r.summary['height_check'] = dict(offset_m=self.offset, maximum_error_m=self.max_error,
                                         evaluations=self.calls, expected=5*self.index+1)
        return r


def digest(obj):
    raw = json.dumps(obj, allow_nan=False, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(raw).hexdigest()


def archive(kg, dt):
    key = 'refinement' if dt == .00025 else 'middle' if kg == 90 else 'endpoints'
    folder = screen.ROOT / PLAN['active_archives'][key]
    return folder / f'contact-first-original-{kg}kg-none.json'


def compact(row):
    keys = ('name', 'dt_s', 'failure', 'execution_completed', 'summary', 'energy',
            'numerical_gates', 'passed_numerical_gates', 'last_tick', 'last_phase')
    result = {k: row[k] for k in keys if k in row}
    result.update(kg=row['inputs']['person']['mass_kg'], decision=screen.assess(row),
                  input_hash=digest(row['inputs']), initialization_hash=digest(row.get('initialization')),
                  initial_frame_hash=digest(row['frames'][:1]), trajectory_hash=digest(row.get('samples')))
    result['transitions'] = []
    for sample in row.get('samples', []):
        state = [sample['supervisor_state'], sample['fault_code']]
        if not result['transitions'] or result['transitions'][-1]['state'] != state:
            result['transitions'].append(dict(state=state, sampled_s=sample['elapsed_i2_2c_s'],
                                              rise_m=sample['rise_m']))
    return result


def simulate(case):
    kg, dt, mode, traces = case
    ref = json.loads((screen.ROOT / 'simulation/scenarios/e02_supported_reference.json').read_bytes())
    mass = math.fsum(item['mass_kg'] for item in json.loads(screen.PACKAGE.read_bytes())['components'])
    cfg = screen.config_for(ref, 'original', float(kg), mass)
    p = screen.inputs.p
    d, x, eyes, _ = p.prepare_reference(p.load_inputs(p.ROOT / 'scenarios/stage_12a1_shared_timeline.json'))
    row = screen.run_case(d, x, eyes, cfg, cfg['name']+'-none', 'none', None, dt,
                          world_class=FixedWorld if mode == 'fixed' else screen.AuditWorld)
    if traces:
        with (traces / f'{mode}-{kg}kg-{dt*1000:g}ms.json').open('x', encoding='utf-8') as fp:
            json.dump(row, fp, allow_nan=False)
    print(case[:3], row['elapsed_s'], row['failure'], row.get('summary', {}).get('terminal_state'),
          row.get('summary', {}).get('fault_code'), flush=True)
    return compact(row)


def pair(a, b):
    if not all(r['execution_completed'] for r in (a, b)):
        return dict(agreement=False, reason='incomplete execution')
    x, y = a['summary'], b['summary']
    rise = abs(x['achieved_rise_m']-y['achieved_rise_m'])
    peak = abs(x['maximum_tension_n']-y['maximum_tension_n'])
    checks = dict(same_inputs=a['input_hash'] == b['input_hash'],
                  same_outcome=all(x[k] == y[k] for k in ('terminal_state', 'fault_code')),
                  numerical=a['passed_numerical_gates'] and b['passed_numerical_gates'],
                  rise=rise <= PLAN['limits']['absolute_achieved_rise_difference_m'],
                  peak=peak <= PLAN['limits']['absolute_peak_tension_difference_n'])
    return dict(kg=a['kg'], agreement=all(checks.values()), checks=checks,
                rise_difference_m=rise, peak_difference_n=peak,
                both_missions_passed=all(r['decision']['reduced_pad_case_passed'] for r in (a, b)))


def sources():
    manifest = screen.source_manifest()
    files = [PROTOCOL, Path(__file__).resolve()]
    for kg, dt in PLAN['fixed_cases_kg_dt_s']:
        path = archive(kg, dt)
        summary = path.with_name('summary.json')
        old = json.loads(summary.read_bytes())
        if not old['sources_unchanged']:
            raise ValueError('Active source drift during archived run')
        for name, sha in old['source_manifest'].items():
            if name.startswith(('simulation/', 'work/')) and manifest.get(name) != sha:
                raise ValueError('Changed model source: '+name)
        files.extend([path, summary])
    for path in files:
        manifest[path.relative_to(screen.ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return manifest


def report(traces=None):
    before = sources()
    cases = PLAN['fixed_cases_kg_dt_s']
    active = [compact(json.loads(archive(*case).read_bytes())) for case in cases]
    jobs = [(*case, 'fixed', traces) for case in cases] + [(*PLAN['fresh_active_control_kg_dt_s'], 'active', traces)]
    with ProcessPoolExecutor(max_workers=len(jobs), mp_context=mp.get_context('spawn')) as pool:
        results = list(pool.map(simulate, jobs))
    control = results.pop()
    for old, row in zip(active, results, strict=True):
        row['matched_start'] = all(old[k] == row[k] for k in (
            'name', 'input_hash', 'initialization_hash', 'initial_frame_hash', 'dt_s'))
        audit = row.get('summary', {}).get('height_check')
        row['held_offset'] = bool(audit and audit['evaluations'] == audit['expected'] and
                                  audit['maximum_error_m'] <= PLAN['limits']['fixed_height_error_m'])
    comparisons = {}
    for name, group in [('active', active), ('fixed', results)]:
        comparisons[name] = [pair(*(r for r in group if r['kg'] == kg)) for kg in (60, 120)]
    return dict(scope=PLAN['scope'], source_manifest=before, sources_unchanged=before == sources(),
                active=active, fixed=results, comparisons=comparisons, fresh_control=control,
                active_reproduced=control == active[cases.index(PLAN['fresh_active_control_kg_dt_s'])])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--traces', type=Path, help='Optional new directory for local trajectories')
    args = parser.parse_args()
    out = args.output
    if out.exists():
        parser.error('Fresh output path required')
    if args.traces:
        args.traces.mkdir(parents=True, exist_ok=False)
    data = report(args.traces)
    with out.open('x', encoding='utf-8', newline='\n') as fp:
        json.dump(data, fp, indent=2, allow_nan=False)
        fp.write('\n')
    print(data['active_reproduced'], data['sources_unchanged'], data['comparisons'])

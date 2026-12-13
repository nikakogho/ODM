"""Same virtual pose and mass, different applied pitch couple. No integration."""
from hashlib import sha256
import json
import math
from pathlib import Path
from types import SimpleNamespace

from scripts import contact_span as span

start, rows, V = span.start, span.rows, span.V
STUDY = start.ROOT/'work/span-sensitivity-v1'


def demanded(target, external_moment):
    """A pure external couple has the same value about both origins."""
    result = vars(target).copy()
    for key in ('moment_about_com_n_m', 'torque_about_lower_n_m'):
        result[key] = V.sub(result[key], (external_moment, 0., 0.))
    return SimpleNamespace(**result)


def check_pose(s, kin, target, tips, limit):
    out = start.measure(s, kin, target, tips)
    wall, loads, _ = rows.evaluate_rows(s, kin, tips)
    out.update(utilization=wall.utilization,
               compression=min(loads)>0, share_ok=out['share'] >= rows.LIMITS['minimum_row_share'],
               accepted=out['matched'] and wall.utilization <= limit)
    return out


def case(s, state, reference, entry, offset, g, limit):
    kin, nominal, _ = state
    couple = entry['kg']*g*offset
    required = demanded(nominal,couple)
    height = -required.moment_about_com_n_m[0]/required.normal_n
    original = span.posed(kin,reference,entry['angle_rad'],entry['translation_m'])
    # Translation in Z and rotation about the midpoint do not change its Y.
    mid = kin['pl'][1]+V.rotate(kin['ql'],V.scale(V.add(*reference),.5))[1]-kin['com'][1]
    half = math.dist(*reference)/2
    margin = half*(1-2*rows.LIMITS['minimum_row_share'])
    frozen = check_pose(s, kin, required, original, limit)
    fit = span.solve(s, kin, required, reference)
    trial = dict(accepted=False, reason=fit.get('reason','No solution'))
    if 'angle_rad' in fit:
        tips = span.posed(kin,reference,fit['angle_rad'],fit['translation_m'])
        trial = check_pose(s, kin, required, tips, limit)
        trial['accepted'] &= fit['matched']
    return dict(kg=entry['kg'], equivalent_offset_m=offset, applied_pitch_Nm=couple,
                required_height_m=height, midpoint_height_m=mid,
                full_height_interval_m=[mid-half,mid+half], share_height_interval_m=[mid-margin,mid+margin],
                within_pair=abs(height-mid)<=half, within_share_bound=abs(height-mid)<=margin,
                within_height_gate=abs(height)<=s.wall_half_height_m*limit,
                frozen=frozen, refitted=trial)


def report():
    inputs = [STUDY/'protocol.json', span.STUDY/'summary.json', start.REPLAY, start.SCENARIO,
              rows.FIXTURE, Path(start.__file__), Path(span.__file__), Path(rows.__file__), Path(__file__)]
    plan, settings, replay, scenario, fixture = [json.loads(p.read_bytes()) for p in inputs[:5]]
    limit = scenario['wall_contact']['maximum_gate_utilization']['value']
    if limit != .8 or not all(r['matched'] for r in settings['cases']):
        raise ValueError('Unexpected geometry or gate')
    s = start.scenario()
    states = {r['person_kg']:start.initial(r,s) for r in replay['runs']}
    if list(states) != plan['cases_kg'] or [r['kg'] for r in settings['cases']] != list(states):
        raise ValueError('Wrong mass grid')
    results = [case(s,states[r['kg']],states[90][2],r,offset,fixture['gravity_m_s2'],limit)
               for r in settings['cases'] for offset in plan['equivalent_offsets_m']]
    return dict(scope=__doc__, hashes={p.relative_to(start.ROOT).as_posix():sha256(p.read_bytes()).hexdigest()
                                       for p in inputs}, height_gate_m=s.wall_half_height_m*limit,
                cases=results)


if __name__ == '__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))

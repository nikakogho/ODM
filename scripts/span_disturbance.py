"""Apply a known external pitch couple during the shared pair replay, without changing contact."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from functools import partial
from hashlib import sha256
import json
import math
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import span_motion as nominal, span_control, span_replay

ROOT, V, rows = nominal.ROOT, nominal.V, nominal.rows
STUDY = ROOT/'work/span-disturbance-v1'
REFERENCE = ROOT/'work/span-motion-v1/summary.json'
PLAN = json.loads((STUDY/'protocol.json').read_bytes())
GRAVITY = json.loads(rows.FIXTURE.read_bytes())['gravity_m_s2']
DERIVATIVE = V.body_derivative
DIGEST = nominal.baseline.digest
# Each output state is evaluated once for control, then four times for RK4.
CLOCK = (0., 0., .5, .5, 1.)
WEIGHTS = (0, 1, 2, 2, 1)


def wave(t):
    fraction = (t-PLAN['onset_s'])/PLAN['ramp_s']
    if fraction <= 0:
        return 0.
    if fraction >= 1:
        return 1.
    return .5*(1.-math.cos(math.pi*fraction))


def integral(t):
    u, ramp = max(0., t-PLAN['onset_s']), PLAN['ramp_s']
    if u >= ramp:
        return u-ramp/2
    return .5*(u-ramp*math.sin(math.pi*u/ramp)/math.pi)


def account(evaluation, tau, omega):
    return replace(evaluation, external_moment_n_m=V.add(evaluation.external_moment_n_m,tau),
                   external_power_w=evaluation.external_power_w+V.dot(tau,omega))


class Disturbed(nominal.SharedWorld):
    """One independent external moment. Wall, support and controller fields stay untouched."""
    def __init__(self, *args, amplitude, **kwargs):
        super().__init__(*args,**kwargs)
        self.amplitude = amplitude
        self.calls = self.derivatives = 0
        self.work = self.impulse = self.max_clock_error = self.peak = 0.
        self.field = (0.,0.,0.)
        self.unforced = self.physics.evaluate
        self.physics.evaluate = self.evaluate

    @contextmanager
    def _boundary(self):
        with super()._boundary():
            if self.tips is None:
                yield
            else:
                with patch.object(V, 'body_derivative', self.derivative):
                    yield

    def derivative(self, *args, **kw):
        self.derivatives += 1
        if self.field[0]:
            kw['lower_torque_n_m'] = V.add(kw['lower_torque_n_m'],self.field)
        return DERIVATIVE(*args,**kw)

    def evaluate(self,s,state,values,context,paid_transport_offset_s=0.):
        tick, stage = divmod(self.calls,5)
        offset = paid_transport_offset_s
        if tick != self.index or abs(offset-CLOCK[stage]*self.dt) > 1e-12:
            raise ValueError('Unexpected evaluation time')
        self.max_clock_error = max(self.max_clock_error,abs(state.time_s-self.initial_time-tick*self.dt))
        t = tick*self.dt+offset
        x = self.amplitude*wave(t)
        self.field = (x,0.,0.)
        evaluation = self.unforced(s,state,values,context,offset)
        self.calls += 1
        if self.calls != self.derivatives:
            raise ValueError('Missing body evaluation')
        if x == 0:
            return evaluation
        # Body state 10:13 stores world angular velocity of the lower rigid body.
        result = account(evaluation,self.field,values[10:13])
        weight = WEIGHTS[stage]*self.dt/6
        self.impulse += x*weight
        self.work += x*values[10]*weight
        self.peak = max(self.peak,abs(x))
        return result

    def result(self):
        result = super().result()
        plateau = self.dt*self.index-PLAN['onset_s']-PLAN['ramp_s']
        expected = self.amplitude*integral(self.dt*self.index)
        result.summary['moment_audit'] = dict(evaluations=self.calls,expected=5*self.index+1,
            reached_plateau=plateau>=0,
            derivatives=self.derivatives,peak_Nm=self.peak,amplitude_Nm=self.amplitude,
            clock_error_s=self.max_clock_error,impulse_Nms=self.impulse,
            impulse_error_Nms=abs(self.impulse-expected),work_J=self.work)
        return result


def reactions(raw, tips):
    law = span_replay.contact_law()
    samples = raw['samples'][1:]
    history = []
    error = delay = 0.
    for frame,sample in zip(raw['frames'],samples):
        t = frame['elapsed_s']
        delay = max(delay,abs(t-sample['elapsed_i2_2c_s']))
        a,b = span_replay.contacts(frame['body_state_26'],tips,law)
        error = max(error,abs(a[1]+b[1]-sample['wall_normal_n']))
        history.append([round(t,6),round(a[1],6),round(b[1],6)])
    return dict(time_and_forces_s_N_N=history, max_error_N=error, max_delay_s=delay,
                consistent=bool(history and len(history)==len(raw['frames'])==len(samples)
                                and delay<1e-8 and error<1e-8))


def simulate(job):
    kg,sign,dt,pair,setting,old,folder = job
    base = json.loads((folder/old['trace_file']).read_bytes())
    if DIGEST(base['frames']) != old['frames_hash'] or DIGEST(base['samples']) != old['trajectory_hash']:
        raise ValueError('Nominal trace mismatch')
    amplitude = kg*GRAVITY*sign*PLAN['equivalent_offset_m']
    s = nominal.screen
    cfg = s.inputs.validate(base['inputs'])
    p = s.inputs.p
    d,x,eyes,_ = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))
    world = partial(Disturbed, pair=pair, setting=setting, amplitude=amplitude)
    raw = s.run_case(d,x,eyes,cfg,old['name'],'none',None,dt,world_class=world)
    print(kg,sign,dt,raw['elapsed_s'],raw['failure'],raw.get('summary',{}).get('fault_code'),flush=True)
    row = dict(nominal.baseline.compact(raw),sign=sign,frames_hash=DIGEST(raw['frames']))
    check = nominal.assess(row,old)
    def prefix(r):
        return [f for f in r['frames'] if f['elapsed_s'] <= PLAN['onset_s']+1e-9]
    row['prefix'] = dict(nominal=DIGEST(prefix(base)),observed=DIGEST(prefix(raw)),
                         count=len(prefix(raw)))
    check['common_prefix'] = bool(prefix(raw)) and row['prefix']['nominal']==row['prefix']['observed']
    check['control'] = sign != 0 or (row['frames_hash']==old['frames_hash'] and
                                     row['trajectory_hash']==old['trajectory_hash'])
    a = row.get('summary',{}).get('moment_audit')
    check['exposure'] = bool(a and a['reached_plateau'] and a['evaluations']==a['expected']==a['derivatives'] and
                             a['peak_Nm']==abs(amplitude) and a['clock_error_s']<1e-8 and
                             a['impulse_error_Nms']<1e-7)
    tips = row.get('summary',{}).get('row_audit',{}).get('local_tips_m')
    row['geometry'] = dict(observed=DIGEST(tips),nominal=DIGEST(old['summary']['row_audit']['local_tips_m']))
    check['geometry'] = row['geometry']['nominal']==row['geometry']['observed']
    row['reactions'] = reactions(raw,tips) if tips else dict(consistent=False)
    check['reconstruction'] = row['reactions']['consistent']
    row['checks'] = check
    return row


def sources():
    hashes,control,poses,_ = nominal.checked_sources()
    base = json.loads(REFERENCE.read_bytes())
    if not base['retain_for_modelling'] or base['hashes'] != hashes or not base['sources_unchanged']:
        raise ValueError('Shared spacing comparison missing or unaccepted')
    extra = json.loads((STUDY/'control-result.json').read_bytes())
    fingerprint,old,job = span_control.inputs()
    fine = extra['row']
    if (not extra['accepted'] or not extra['sources_unchanged'] or fingerprint!=extra['hashes']
            or (fine['kg'],fine['dt_s'])!=job[:2] or not span_control.check(fine,old)['accepted']):
        raise ValueError('Fine 110 kg reference failed')
    files = [REFERENCE, STUDY/'protocol.json',STUDY/'control-result.json',Path(__file__),
             STUDY/'summary.json',STUDY/'verification.json',Path(span_replay.__file__)]
    return ({p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in files},
            control['summary']['row_audit']['local_tips_m'], poses,
            {(r['kg'],r['dt_s']):r for r in [*base['rows'],fine]})


def report(folder):
    before,pair,poses,ref = sources()
    jobs = [(k,sign,dt,pair,poses[k],ref[k,dt],folder) for k,sign,dt in PLAN['cases_kg_sign_dt_s']]
    with ProcessPoolExecutor(max_workers=len(jobs),mp_context=mp.get_context('spawn')) as pool:
        trials = list(pool.map(simulate,jobs,timeout=1800))
    original = json.loads((STUDY/'summary.json').read_bytes())
    for row,first in zip(trials,original['rows'],strict=True):
        keys = ('kg','dt_s','sign','initialization_hash','input_hash','trajectory_hash','frames_hash')
        row['checks']['repeat'] = all(row.get(k) is not None and row[k]==first[k] for k in keys)
    comparisons = []
    for kg, sign in [(110,1),(120,1),(120,-1)]:
        a,b = (r for r in trials if r['kg']==kg and r['sign']==sign)
        pair_result = nominal.baseline.pair(a,b)
        comparisons.append(dict(pair_result,kg=kg,sign=sign,matched_checks=a['checks']==b['checks'],
                                both_pass_all=all(all(r['checks'].values()) for r in (a,b))))
    audit_keys = ('control','common_prefix','geometry','exposure','reconstruction','repeat','matched_start')
    return dict(scope=PLAN['scope'],hashes=before,sources_unchanged=before==sources()[0],
                verified=before==sources()[0] and original['sources_unchanged']
                and all(r['checks'][k] for r in trials for k in audit_keys),
                rows=trials,comparisons=comparisons)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--nominal-traces',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output required')
    result = report(args.nominal_traces)
    with args.output.open('x',encoding='utf-8',newline='\n') as out:
        print(json.dumps(result,indent=2,allow_nan=False),file=out)

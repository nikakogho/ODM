"""One-second virtual roll pulse at both endpoint masses. Truncate each run at the first fault."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import math
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import common_cases as cases, common_command as prior

runs = cases.runs
ROOT = runs.ROOT
PLAN = dict(startS=1.5, releaseS=2.5, peakS=2., modes=['separate', 'shared'],
            profile='Squared sine over one second, zero outside. Same peak and first-second integral.',
            stop='First fault, numerical gate failure, or normal termination. No post-fault assessment.',
            grid=runs.PLAN)


def pulse(t):
    u = t-PLAN['startS']
    return math.sin(math.pi*u)**2 if 0 < u < 1 else 0.


def integral(t):
    u = max(0., min(1., t-PLAN['startS']))
    return .5*u - math.sin(2*math.pi*u)/(4*math.pi)


def sources():
    before = json.loads((ROOT/prior.OUTPUT).read_bytes())['sources']
    for file, digest in before.items():
        if sha256((ROOT/file).read_bytes()).hexdigest() != digest:
            raise ValueError('Different common command source')
    return {**before, **{p: sha256((ROOT/p).read_bytes()).hexdigest()
                         for p in (prior.OUTPUT, 'scripts/pulse_cases.py', 'scripts/contact_rows.py')}}


class ComparisonEnd(Exception):
    pass


class Saved(Exception):
    pass


def run(payload):
    folder, task, hashes, identity, mode = payload
    original = runs.run
    screen = runs.study.nominal.screen
    integrate = screen.run_case
    name = runs.name(task)
    stamp = dict(mode=mode, identities=identity, study=PLAN)
    records = []

    class Pulse(runs.Roll):
        def evaluate(self, s, state, values, context, paid_transport_offset_s=0.):
            control = self.calls % 5 == 0 and self.index % self.controller_stride == 0
            result = super().evaluate(s, state, values, context, paid_transport_offset_s)
            if control:
                records.append(dict(t=self.index*self.dt, turn=self.field[2], impulse=self.impulse,
                                    minShare=self.audit['minimum_share'], maxUse=self.audit['maximum_utilization'],
                                    losses=sum(self.audit['loss_evaluations']), contactCalls=self.audit['evaluations'],
                                    calls=self.calls, lowerRateZ=values[12], rotation=list(self.orientation_error)))
            return result

    def capture(*args, world_class, **kwargs):
        world = []
        def observe(*a, **kw):
            w = world_class(*a, **kw)
            world.append(w)
            step = w._step
            def stop_at_event():
                bad = any(w.energy[k] > v for k,v in prior.LIMITS.items())
                step()
                if w.fault != 'NONE' or bad:
                    raise ComparisonEnd('energy' if bad else 'fault')
            w._step = stop_at_event
            return w
        raw = integrate(*args, world_class=observe, **kwargs)
        w, = world
        data = dict(raw=raw, history=records, amplitude=w.amplitude, speed=w.s.cruise_speed_m_per_s,
                    fault=w.fault, samples=w.samples if not raw['execution_completed'] else None,
                    impulse=w.impulse, peak=w.peak, calls=w.calls, derivatives=w.derivatives,
                    maxClockError=w.max_clock_error, hashes=hashes, **stamp)
        with (folder/name).open('x', encoding='utf-8') as f:
            json.dump(data, f, allow_nan=False)
        print(mode, name, w.fault, raw['failure'], w.index*w.dt, flush=True)
        raise Saved()

    def save(args):
        try:
            with patch.object(screen, 'run_case', capture):
                original(args)
        except Saved:
            pass

    select = cases.command if mode == 'shared' else lambda requested, enabled: requested
    with patch.object(runs, 'run', save), patch.object(runs, 'Roll', Pulse), \
            patch.object(cases, 'command', select), patch.object(cases, 'PLAN', PLAN), \
            patch.object(runs.study, 'wave', pulse), patch.object(runs.study, 'integral', integral):
        cases.run((folder, task, hashes, stamp))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    args = parser.parse_args()
    identity = sources()
    hashes, grid, _ = runs.inputs()
    args.folder.mkdir()
    for mode in PLAN['modes']:
        (args.folder/mode).mkdir()
    jobs = [(args.folder/m, t, hashes, identity, m) for t in grid if t[1][1][1] for m in PLAN['modes']]
    if len(jobs) != 16:
        raise ValueError('Unexpected grid')
    with ProcessPoolExecutor(max_workers=12, mp_context=mp.get_context('spawn')) as pool:
        list(pool.map(run, jobs, timeout=runs.PLAN['batchSeconds']))
    if identity != sources() or hashes != runs.inputs()[0]:
        raise ValueError('Sources changed')

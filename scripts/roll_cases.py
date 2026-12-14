"""One virtual roll disturbance grid on the slower 40 kg reference. Save unabridged local evidence."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import approach_study as a

study = a.b.study
ROOT = a.ROOT
PLAN = dict(axis='world Z', equipment=40, kg=[60, 120], lower=.4, scale=.9,
            signs=[0, 1, -1], steps=[.0005, .00025], maxCases=12, caseSeconds=600, batchSeconds=1800,
            question='Does a sideways moment expose unequal tensions in the existing two-drive model?',
            control='Keep previous wave, amplitude, onset, support and controller. No tuning.')


class Roll(study.Disturbed):
    def derivative(self, *args, **kw):
        self.derivatives += 1
        if self.field[2]:
            kw['lower_torque_n_m'] = study.V.add(kw['lower_torque_n_m'], self.field)
        return study.DERIVATIVE(*args, **kw)

    def evaluate(self, s, state, values, context, paid_transport_offset_s=0.):
        tick, stage = divmod(self.calls, 5)
        offset = paid_transport_offset_s
        if tick != self.index or abs(offset-study.CLOCK[stage]*self.dt) > 1e-12:
            raise ValueError('Unexpected evaluation time')
        self.max_clock_error = max(self.max_clock_error, abs(state.time_s-self.initial_time-tick*self.dt))
        z = self.amplitude*study.wave(tick*self.dt+offset)
        self.field = (0., 0., z)
        evaluation = self.unforced(s, state, values, context, offset)
        self.calls += 1
        if self.calls != self.derivatives:
            raise ValueError('Missing body evaluation')
        if z == 0:
            return evaluation
        result = study.account(evaluation, self.field, values[10:13])
        weight = study.WEIGHTS[stage]*self.dt/6
        self.impulse += z*weight
        self.work += z*values[12]*weight
        self.peak = max(self.peak, abs(z))
        return result


def inputs():
    hashes, tasks, base = a.study.inputs()
    for name in (a.OUTPUT, 'scripts/approach_study.py', 'scripts/roll_cases.py'):
        hashes[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    grid = [(PLAN['scale'], task) for task in tasks if task[0] == PLAN['lower']]
    if (len(grid) != PLAN['maxCases'] or any(job[4] != PLAN['equipment'] for _, (_, job) in grid)
            or sorted(job[:3] for _, (_, job) in grid) != sorted((k, s, dt) for k in PLAN['kg']
                for s in PLAN['signs'] for dt in PLAN['steps'])):
        raise ValueError('Different scope')
    return hashes, grid, base


def name(task):
    kg, sign, dt = task[1][1][:3]
    return f'{kg}-{sign}-{round(dt*1e6)}.json'


def run(payload):
    folder, task, hashes = payload
    path = folder/name(task)
    if path.exists():
        raise ValueError('Fresh cases required')
    original = a.b.measure
    saved = {}
    def capture(raw, old, reference):
        case = original(raw, old, reference)
        saved['raw'] = raw
        return case
    with patch.object(study, 'Disturbed', Roll), patch.object(a.b, 'measure', capture):
        result, compact, record = a.run(task)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(dict(hashes=hashes, protocol=PLAN, result=result, compact=compact,
                       record=record, raw=saved['raw']), stream, allow_nan=False)
    return path.name


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    args = parser.parse_args()
    hashes, grid, _ = inputs()
    args.folder.mkdir()
    with ProcessPoolExecutor(max_workers=12, mp_context=mp.get_context('spawn')) as pool:
        print(list(pool.map(run, [(args.folder, task, hashes) for task in grid], timeout=PLAN['batchSeconds'])))
    if hashes != inputs()[0]:
        raise ValueError('Source changed')

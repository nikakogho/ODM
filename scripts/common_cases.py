"""Test shared current requests in the same virtual two-axis roll experiment."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import math
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import roll_probe as probe


runs = probe.runs
ROOT = probe.ROOT
TIMING = 'project/roll-timing.json'
COLUMNS = (*probe.COLUMNS, 'eligible', 'request_left', 'request_right',
           'sent_left', 'sent_right', 'speed_left', 'speed_right')
PLAN = dict(change='Mean of two phase current requests only while healthy, enabled and coupled.',
            unchanged='Separate drives and movement. No changes to feedback gains or limits.',
            comparison='Through the first fault or energy failure in either history. Preserve later failures.',
            grid=runs.PLAN)


def sources():
    prior = json.loads((ROOT/TIMING).read_bytes())['sources']
    files = {**probe.hashes(), **{p: sha256((ROOT/p).read_bytes()).hexdigest()
             for p in ('scripts/roll_timing.py', TIMING, 'scripts/common_cases.py')}}
    if any(files[p] != v for p, v in prior.items()):
        raise ValueError('Changed timing sources')
    return files


def command(pair, eligible):
    if not eligible:
        return pair
    mean = (pair[0]+pair[1])/2
    return (mean, mean)


def run(payload):
    folder, task, hashes, identity = payload
    trace = []

    class Shared(runs.Roll):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.original_axis = self.physics.axis_update
            self.physics.axis_update = self.observe_command

        def observe_command(self, s, axis, *args, **kwargs):
            if axis is not self.state.axes[('left', 'right')[len(self.sent)]]:
                raise ValueError('Unexpected axis order')
            self.sent.append(axis.phase_command_a)
            return self.original_axis(s, axis, *args, **kwargs)

        def evaluate(self, s, state, values, context, paid_transport_offset_s=0.):
            # On stage zero both controllers have written their requests. Neither
            # axis has advanced. Never touch the four body integration stages.
            if self.calls % 5 == 0:
                axes = [state.axes[k] for k in ('left', 'right')]
                self.requests = tuple(a.phase_command_a for a in axes)
                self.speeds = [a.omega_rad_per_s*self.base.i21.a5b.capstan_radius_m for a in axes]
                self.eligible = (self.fault == 'NONE' and self.motor_active and
                                 all(a.clutch_locked and not a.limiter_tripped and
                                     a.fault_code == 'NONE' for a in axes))
                self.expected = command(self.requests, self.eligible)
                if self.eligible:
                    for axis, value in zip(axes, self.expected, strict=True):
                        axis.phase_command_a = value
            return super().evaluate(s, state, values, context, paid_transport_offset_s)

        def _step(self):
            self.sent = []
            tick = self.index
            ledger = [self.energy[k] for k in (*probe.LEDGER, 'interface_mismatch_j')]
            super()._step()
            if tick != len(trace) or self.elapsed != tick*self.dt:
                raise ValueError('Nonconsecutive state')
            moved = self.index != tick
            if tuple(self.sent) != (self.expected if moved else ()):
                raise ValueError('Unmatched applied commands')
            tension = [float(self.evaluation.lines[k]['tension']) for k in ('left', 'right')]
            trace.append([self.elapsed, *ledger, self.max_tension, *tension,
                          tick % self.controller_stride == 0, math.hypot(*self.orientation_error),
                          self.s.maximum_body_tilt_rad, self.fault != 'NONE',
                          self.eligible, *self.requests, *(self.sent if moved else [0., 0.]), *self.speeds])

    name = runs.name(task)
    with patch.object(runs, 'Roll', Shared):
        runs.run((folder, task, hashes))
    with (folder/(name+'.npz')).open('xb') as f:
        np.savez_compressed(f, trace=np.array(trace), columns=COLUMNS, identity=json.dumps(identity),
                            experiment=json.dumps(PLAN))
    print(name, len(trace), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    args = parser.parse_args()
    identity = sources()
    inputs, grid, _ = runs.inputs()
    prior = json.loads((ROOT/probe.BASE).read_bytes())
    if any(prior['sources'][k] != v for k, v in inputs.items()):
        raise ValueError('Changed roll reference')
    args.folder.mkdir()
    with ProcessPoolExecutor(max_workers=12, mp_context=mp.get_context('spawn')) as pool:
        list(pool.map(run, [(args.folder, task, inputs, identity) for task in grid],
                      timeout=runs.PLAN['batchSeconds']))
    if sources() != identity or inputs != runs.inputs()[0]:
        raise ValueError('Changed inputs during replay')

"""Replay the eight disturbed climbs. Capture the energy ledger at each state time."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import math
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import roll_cases as runs


ROOT = runs.ROOT
BASE = 'project/roll-response.json'
FILES = [BASE, 'scripts/roll_probe.py', 'simulation/src/odm_sim/stage12a2_owned_kernel.py',
         'simulation/src/odm_sim/stage12a2_energy_ports.py', 'simulation/src/odm_sim/e04_split_drive.py',
         'simulation/scripts/run_e04_campaign.py', 'scripts/contact_assisted_screen.py']
LEDGER = ('maximum_interface_mismatch_j', 'maximum_rotor_residual_j', 'maximum_body_residual_j')
COLUMNS = ('time_s', *LEDGER, 'signed_j', 'max_tension_n', 'left_n', 'right_n',
           'controller', 'tilt_rad', 'limit_rad', 'fault')


def hashes():
    return {name: sha256((ROOT/name).read_bytes()).hexdigest() for name in FILES}


def run(payload):
    folder, task, sources, identity = payload
    trace = []

    class Probe(runs.Roll):
        def _step(self):
            # The controller reads state k. EnergyWorld accumulates the k to k+1
            # work after that decision. Pair the decision with the incoming ledger.
            tick = self.index
            ledger = [self.energy[k] for k in (*LEDGER, 'interface_mismatch_j')]
            super()._step()
            if tick != len(trace) or self.elapsed != tick*self.dt:
                raise ValueError('Skipped or repeated state')
            tension = [float(self.evaluation.lines[k]['tension']) for k in ('left', 'right')]
            trace.append([self.elapsed, *ledger, self.max_tension, *tension,
                          tick % self.controller_stride == 0, math.hypot(*self.orientation_error),
                          self.s.maximum_body_tilt_rad, self.fault != 'NONE'])

    name = runs.name(task)
    with patch.object(runs, 'Roll', Probe):
        runs.run((folder, task, sources))
    with (folder/(name+'.npz')).open('xb') as f:
        np.savez_compressed(f, trace=np.array(trace), columns=COLUMNS, identity=json.dumps(identity))
    print(name, len(trace), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    args = parser.parse_args()
    original = hashes()
    inputs, grid, _ = runs.inputs()
    reference = json.loads((ROOT/BASE).read_bytes())
    jobs = [(args.folder, t, inputs, original) for t in grid if t[1][1][1]]
    if len(jobs) != 8 or any(reference['sources'][k] != v for k, v in inputs.items()):
        raise ValueError('Reference changed')
    args.folder.mkdir()
    with ProcessPoolExecutor(max_workers=8, mp_context=mp.get_context('spawn')) as pool:
        list(pool.map(run, jobs, timeout=runs.PLAN['batchSeconds']))
    if original != hashes() or inputs != runs.inputs()[0]:
        raise ValueError('Source changed during replay')

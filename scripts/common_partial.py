"""Preserve incomplete shared-command runs before the older reducer reads terminal samples."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import common_cases as cases


def run(payload):
    runs = cases.runs
    folder, task, hashes, identity = payload
    original = runs.run
    screen = runs.study.nominal.screen
    integrate = screen.run_case

    class Incomplete(Exception):
        pass

    def capture(*args, world_class, **kwargs):
        world = []
        def observe(*a, **kw):
            w = world_class(*a, **kw)
            world.append(w)
            return w
        raw = integrate(*args, world_class=observe, **kwargs)
        if raw['execution_completed']:
            return raw
        w, = world
        print(runs.name(task), raw['failure'], raw['last_tick'], w.fault, flush=True)
        record = dict(incomplete=True, hashes=hashes, protocol=runs.PLAN, raw=raw,
                      collector=sha256(Path(__file__).read_bytes()).hexdigest(),
                      partialSamples=w.samples, fault=w.fault, amplitude=w.amplitude,
                      speed=w.s.cruise_speed_m_per_s, dt=w.dt)
        with (folder/runs.name(task)).open('x', encoding='utf-8') as f:
            json.dump(record, f, allow_nan=False)
        raise Incomplete()

    def save(args):
        try:
            with patch.object(screen, 'run_case', capture):
                original(args)
        except Incomplete:
            pass
    with patch.object(runs, 'run', save):
        cases.run(payload)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    parser.add_argument('--names', required=True, nargs='+')
    args = parser.parse_args()
    inputs, grid, _ = cases.runs.inputs()
    identity = cases.sources()
    jobs = [(args.folder, t, inputs, identity) for t in grid if cases.runs.name(t) in args.names]
    if len(jobs) != len(args.names) or any((args.folder/n).exists() for n in args.names):
        raise ValueError('Specify only missing cases')
    with ProcessPoolExecutor(max_workers=len(jobs), mp_context=mp.get_context('spawn')) as pool:
        list(pool.map(run, jobs, timeout=cases.runs.PLAN['batchSeconds']))
    if cases.sources() != identity or inputs != cases.runs.inputs()[0]:
        raise ValueError('Changed sources during replay')

"""Retest the virtual pulse after relocating the two simulated force points."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import pulse_geometry as geo


pc = geo.study.pc
ROOT, runs = pc.ROOT, pc.runs
primary = runs.a.study.primary
screen = runs.study.nominal.screen
PLAN = dict(riseMm=100, experiment=pc.PLAN, modes=pc.PLAN['modes'], maxCases=24,
            adjustment='Use the mass-specific initial directions from the frozen pose comparison.',
            gate='Require original initialization checks and the same two-contact start procedure.')


def sources():
    prior = json.loads((ROOT/geo.OUTPUT).read_bytes())['sources']
    files = [geo.OUTPUT, geo.study.OUTPUT, 'scripts/raised_cases.py',
             'simulation/src/odm_sim/e02_engineering_inputs.py', 'scripts/span_motion.py']
    hashes = {**pc.sources(), **prior}
    for name, digest in hashes.items():
        if sha256((ROOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Different geometry source')
    return {**hashes, **{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files}}


def adjust(cfg):
    rows = json.loads((ROOT/geo.OUTPUT).read_bytes())['rows']
    changed = deepcopy(cfg)
    for side in ('left','right'):
        directions = {tuple(r[side+'LocalPerRise']) for r in rows if r['kg']==cfg['person']['mass_kg']}
        direction, = directions
        name = side+'_eye_lower_local_m'
        changed['geometry'][name] = [x+PLAN['riseMm']*.001*y for x,y in
                                     zip(cfg['geometry'][name], direction, strict=True)]
    return changed


class StartObserved(Exception):
    pass


def preflight(job):
    from simulation.scripts.run_e04_campaign import frame
    original = screen.inputs.prepare
    record = {}
    def prepare(d,x,eyes,c):
        cfg = screen.inputs.validate(adjust(c))
        data = original(d,x,eyes,cfg)
        init = data[-1]
        record.update(inputHash=geo.study.DIGEST(cfg), initialHash=geo.study.DIGEST(init),
                      ready=init['ready'], gates=init['initialization_gates'])
        return data
    def check(*args, world_class, **kwargs):
        def observe(*a, **kw):
            w = world_class(*a, **kw)
            f = frame(w)
            record.update(startHash=geo.study.DIGEST(f), startFault=w.fault,
                          tips=w.tips, wrenchError=w.audit['initial_wrench_error'],
                          eyeM=[f['lines'][k]['eye_m'] for k in ('left','right')],
                          comM=f['com_m'], loads=w.audit['initial_normals_N'])
            return w
        # The initial frame has no dependence on the subsequent controller choice.
        dynamics, initial, eyes, cfg, name, _, _, dt = args
        dynamic, state, fit, init = prepare(dynamics, initial, eyes, cfg)
        if init['ready']:
            case = screen.inputs.p.ascent.Case(name,'none',None)
            observe(dynamic,case,state,fit,dt_s=dt,brake_apply_s=.03)
        raise StartObserved()
    try:
        with patch.object(screen, 'run_case', check):
            runs.a.run(job)
    except StartObserved:
        pass
    record.update(kg=job[1][1][0],dt=job[1][1][2])
    return record


def run(payload):
    folder, task, inputs, identity, mode = payload
    original = primary.configuration
    def change(cfg, mass):
        return adjust(original(cfg, mass))
    with patch.object(primary, 'configuration', change):
        pc.run(payload)


def starts(grid):
    return [preflight(job) for job in grid if job[1][1][1] == 0]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    args = parser.parse_args()
    identity = sources()
    inputs, grid, _ = runs.inputs()
    args.folder.mkdir()
    with ProcessPoolExecutor(max_workers=12, mp_context=mp.get_context('spawn')) as pool:
        initial = list(pool.map(preflight, [job for job in grid if job[1][1][1] == 0]))
        with (args.folder/'starts.json').open('x', encoding='utf-8') as stream:
            json.dump(dict(inputs=inputs, sources=identity, plan=PLAN, starts=initial), stream, allow_nan=False)
        if len(initial)!=4 or not all(r['ready'] and r['startFault']=='NONE' and
                r['wrenchError']<=1e-7 and min(r['loads'])>0 for r in initial):
            raise ValueError('Failed changed start')
        print('All four starts accepted', flush=True)
        for mode in PLAN['modes']:
            (args.folder/mode).mkdir()
        jobs = [(args.folder/m, t, inputs, identity, m) for t in grid for m in PLAN['modes']]
        jobs.sort(key=lambda j:j[1][1][1][2])
        if len(jobs) != PLAN['maxCases']:
            raise ValueError('Changed grid')
        list(pool.map(run, jobs, timeout=runs.PLAN['batchSeconds']))
    if inputs!=runs.inputs()[0] or identity!=sources():
        raise ValueError('Changed sources')

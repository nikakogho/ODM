"""Test the original start criteria with full tensors before any virtual climb."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import nullcontext
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import spatial_body as model

ROOT = model.ROOT
inputs,V,b = model.inputs,model.V,model.b
PLAN = dict(kg=[60,110,120],profile='middle',gapMm=model.GAP_MM,origins=['control','hip','waist'],
            steps=[.001,.0005],duration=4.,assignment='boxes',cases=15,
            rule='One original control per mass, two time steps per new origin. Stop before ascent.')


def hashes():
    sources = model.hashes()
    files = ['scripts/spatial_start.py','simulation/scenarios/stage_12a1_shared_timeline.json']
    return {**sources,**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def reference():
    p = inputs.p
    return p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))[:3]


def grid():
    return [(kg,origin,step) for step in reversed(PLAN['steps']) for kg in PLAN['kg']
            for origin in PLAN['origins'] if origin!='control' or step==PLAN['steps'][0]]


def name(key):
    kg,origin,step = key
    return f'{kg}-{origin}-{round(1e6*step)}.json'


def attempt(key,base,pair,profile,out):
    kg,origin,step = key
    cfg = model.configuration(kg)
    old, = [v for v in model.read('project/segment-results.json')['rows'] if
            v['kg']==kg and v['assignment']=='boxes' and v['sign']==0 and v['dt_s']==.0005]
    if b.digest(cfg)!=old['input_hash'] or cfg['initialization']['settle_duration_s']!=PLAN['duration']:
        raise ValueError('Changed baseline')
    cfg['initialization']['settle_dt_s'] = step
    adapter = nullcontext()
    scope = nullcontext()
    if origin!='control':
        prepared,matrix = model.shifted(*base,cfg,profile,origin)
        tag = prepared[0].i22b.i21.a5b.body.upper_inertia_local_kg_m2
        adapter = patch.object(inputs,'adapt',lambda *args:prepared)
        scope = model.tensor_scope(tag,matrix)
        out['spatial'] = prepared[3]
    with scope as counts,adapter:
        dynamic,state,eyes,report = inputs.prepare(*base,cfg)
        out.update(initialization=b.digest(report),gates=report['initialization_gates'],
                   audit=report['initial_audit'],ready=report['ready'],
                   settling={k:v for k,v in report['settling'].items() if k!='samples'},
                   calls=counts,controlMatch=None)
        kin = V._kinematics(dynamic.i22b.i21.a5b.body,state.body_state_26)
        out['pose'] = {k:kin[k] for k in ('ql','qu','pl','pu','com')}
        if counts is not None and min(counts)<1:
            raise ValueError('Missing full tensor evaluations')
        if origin=='control':
            out['controlMatch'] = out['initialization']==old['initialization_hash']
            if not out['controlMatch']:
                raise ValueError('Control initialization mismatch')
        if not report['ready']:
            return
        setting = {}
        case = inputs.p.ascent.Case(cfg['name']+'-none','none',None)
        with patch.object(b.nominal,'register',b.rebalance):
            world = b.nominal.SharedWorld(dynamic,case,state,eyes,dt_s=.0005,brake_apply_s=.03,
                                          pair=pair,setting=setting)
        out.update(setting=setting,settingHash=b.digest(setting),wrenchError=world.audit['initial_wrench_error'])
        if origin=='control' and out['settingHash']!=old['setting_hash']:
            raise ValueError('Control contact mismatch')


def setup():
    # The simulation reference includes runtime objects that cannot cross processes.
    global BASE
    BASE = reference()


def collect(key,pair,profile):
    out = dict(kg=key[0],origin=key[1],dt=key[2],error=None)
    try:
        attempt(key,BASE,pair,profile,out)
    except Exception as exc:
        out.update(error=f'{type(exc).__name__}: {exc}')
    return out


def run(folder):
    before = hashes()
    profile, = [p for p in model.profiles() if p['id']==PLAN['profile']]
    _,pair,_,_,_ = model.jobs.primary.sources()
    if len(set(map(name,grid())))!=PLAN['cases']:
        raise ValueError('Wrong grid')
    folder.mkdir(parents=True,exist_ok=False)
    metadata = dict(plan=PLAN,sources=before,profile=profile,pair=b.digest(pair))
    (folder/'inputs.json').write_text(json.dumps(metadata),encoding='utf-8')
    with ProcessPoolExecutor(max_workers=8,initializer=setup,mp_context=mp.get_context('spawn')) as pool:
        pending = {pool.submit(collect,key,pair,profile):key for key in grid()}
        for future in as_completed(pending,timeout=1800):
            key = pending[future]
            out = future.result()
            with (folder/name(key)).open('x',encoding='utf-8',newline='\n') as stream:
                print(json.dumps(out,allow_nan=False,indent=2),file=stream)
            print(key,out['error'],out.get('ready'),flush=True)
    if before!=hashes():
        raise ValueError('Changed sources')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    run(parser.parse_args().folder)

"""Start the ordinary four-second preparation at the original geometry with the two contacts already fixed."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from math import atan2
import multiprocessing as mp
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts import loaded_start as frozen

body,b,inputs,V = frozen.body,frozen.b,frozen.inputs,frozen.V
OUTPUT = 'project/loaded-fixed.json'


def hashes():
    return {**frozen.hashes(),**{k:sha256((body.ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/loaded_fixed.py',frozen.OUTPUT)}}


def worker(key):
    i,step = key
    data = body.records()
    cfg = body.cargo.configuration(60)
    cfg['initialization']['settle_dt_s'] = step
    if cfg['initialization']['settle_duration_s']!=4:
        raise ValueError('Changed settle duration')
    props = body.properties(cfg,data,i)
    base = body.start.reference()
    prepared,scope = body.prepare(base,cfg,data[0],props)
    # Only the two local contact coordinates carry over. No state is copied.
    witness = data[2][i]['attempts']['hip'][-1]
    goal = V.quat_from_axis_angle((1.,0.,0.),witness['lowerPitch'])
    tips = frozen.span.posed(dict(ql=goal),body.pair(),data[3]['angle'],.020)
    holder = SimpleNamespace(tips=tips,audit=dict(evaluations=0,maximum_utilization=0.,
        max_abs_lateral_offset_m=0.,max_abs_yaw_moment_Nm=0.,max_power_difference_W=0.,
        minimum_normal_N=[float('inf')]*2,loss_evaluations=[0,0],minimum_share=1.,below_share_evaluations=0))
    # Record the accepted states separately from intermediate RK stages.
    n = round(4/step)
    events = {'below':[],'oneLost':[],'bothLost':[]}
    def contact(*args):
        index = holder.audit['evaluations']
        values = frozen.rows.RowWorld.contact(holder,*args)
        if index<=5*n and index%5==0:
            s,_,state,_,_ = args
            kin = V._kinematics(s.i21.a5b.body,state)
            _,loads,_ = frozen.rows.evaluate_rows(s,kin,tips)
            if min(loads)<.1*sum(loads) or sum(loads)==0:
                events['below'].append(index//5)
            if min(loads)==0:
                events['oneLost'].append(index//5)
            if max(loads)==0:
                events['bothLost'].append(index//5)
        return values
    def measure(dynamic,state):
        kin = V._kinematics(dynamic.i22b.i21.a5b.body,state.body_state_26)
        wall,loads,_ = frozen.rows.evaluate_rows(dynamic.i22b,kin,tips)
        l,u = [2*atan2(kin[k][1],kin[k][0]) for k in ('ql','qu')]
        return dict(lowerDeltaRad=l-witness['lowerPitch'],upperDeltaRad=u-witness['upperPitch'],
                    loadsN=loads,share=min(loads)/sum(loads) if sum(loads) else 0.,saturated=wall.saturated)
    initial = measure(*prepared[:2])
    with scope as calls,patch.object(inputs,'adapt',return_value=prepared), \
            patch.object(frozen.transition,'_contact_wrenches',contact):
        dynamic,state,_,report = inputs.prepare(*base,cfg)
        final = measure(dynamic,state)
    audit = holder.audit
    if not min(calls) or not audit['evaluations']:
        raise ValueError('Missing tensor or contact evaluations')
    if audit['evaluations']!=5*n+14:
        raise ValueError('Unexpected settle and audit schedule')
    samples = {k:dict(count=len(v),firstS=v[0]*step if v else None,lastS=v[-1]*step if v else None)
               for k,v in events.items()}
    return dict(placedKg=props['placedKg'],step=step,initial=initial,final=final,samples=samples,
                sampleCount=n+1,continuousShare=not audit['below_share_evaluations'],
                gates=report['initialization_gates'],ready=report['ready'],audit=report['initial_audit'],
                contacts=audit,tensorCalls=calls,
                settling={k:v for k,v in report['settling'].items() if k!='samples'})


def report():
    before = hashes()
    ref = body.read(frozen.OUTPUT)
    if ref['sources']!=frozen.hashes() or not all(r['matched'] for r in ref['checks']):
        raise ValueError('Missing frozen control')
    keys = [(i,step) for step in (.001,.0005) for i in (0,1)]
    with ProcessPoolExecutor(max_workers=4,mp_context=mp.get_context('spawn')) as pool:
        checks = list(pool.map(worker,keys,timeout=600))
    if before!=hashes():
        raise ValueError('Inputs changed')
    return dict(sources=before,depthMm=20,checks=checks)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)

"""Reproduce two moving approaches and change the coupled line forces on the same grid."""
import argparse
from hashlib import sha256
import json
from math import exp,pi
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import late_floor as late

line,DT,PLAN,EVENT = late.cases.line,late.DT,late.PLAN,late.EVENT
step,require,read = line.step,late.require,late.read
ROOT = line.restart.ROOT


def sources():
    pin = late.sources()
    require(read(late.OUTPUT)['sources']==pin,'Changed approach inputs')
    return {**pin,**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (late.OUTPUT,'scripts/contact_work_cases.py')}}


def run(ctx,m,snapshot,ramp,trial):
    # Observe the instantaneous line states only at the start of each step.
    # The inner iterations evaluate additional states, which must be excluded.
    body,solve = step.body,step.coupled
    inside = False
    lines = []
    rejected = {}
    d = ctx[0].i21.a5b.drive
    floor = d.tail_tension_n/exp(d.capstan_mu*2*pi*d.capstan_wraps)

    def observe(*args,**kwargs):
        out,r,raw = body(*args,**kwargs)
        if not inside:
            lines.append([[x['chord'],x['energy_port']['stored_energy_j'],
                           x['energy_port']['damping_power_w'],x['energy_port']['material_flux_power_w'],
                           x['tension']] for x in (raw['left'],raw['right'])])
        return out,r,raw

    def coupled(*args):
        nonlocal inside
        inside = True
        try:
            result = solve(*args)
            if result[5]<floor:
                rejected.update(index=len(lines)-1,proposedN=result[5],floorN=floor,
                                incomingN=args[-1][1]['pull'])
            return result
        finally:
            inside = False

    changes = dict(EVENT=EVENT,PLAN=dict(PLAN,ramp=ramp))
    with patch.multiple(line,**changes),patch.object(step,'body',observe),patch.object(step,'coupled',coupled):
        try:
            summary,trace,errors = line.replay(ctx,m,snapshot,trial)
        except ValueError as exc:
            if not rejected or str(exc)!='Applied pull outside traction interval':
                raise
            # The rejected candidate made no update. Recover the accepted prefix
            # by stopping immediately before the offending step, without
            # crediting the unused output of its floor or drive solve.
            before = np.array(lines)
            lines.clear()
            with patch.object(line,'PLAN',dict(line.PLAN,observeS=rejected['index']*DT)):
                summary,trace,errors = line.replay(ctx,m,snapshot,trial)
            require(np.array_equal(before,lines) and summary['stop'] is None
                    and summary['end']['pullN']==rejected['incomingN'],'Different accepted prefix')
            summary['stop'] = 'applied pull below traction interval'
            summary['rejected'] = rejected
    require(len(lines)==len(trace),'Missing step observations')
    return summary,trace,errors,np.array(lines)


def generate(approach,folder):
    pin = sources()
    previous = read(late.OUTPUT)
    raw = (approach/'snapshot.json').read_bytes()
    require(sha256(raw).hexdigest()==previous['stateHash'] and late.report(approach)==previous,
            'Changed approach or restart')
    snapshot = json.loads(raw)
    ctx,m,_,_ = line.cases.replay.climb.initial(PLAN['kg'],PLAN['profile'])
    folder.mkdir()
    hashes = {}
    # Prove both controls before either change.
    for trial in (False,True):
        for label,ramp in late.cases.pair.RAMPS.items():
            key = label+('-coupled' if trial else '-control')
            summary,trace,errors,lines = run(ctx,m,snapshot,ramp,trial)
            if not trial:
                with np.load(approach/(label+'.npz'),allow_pickle=False) as original:
                    require(np.array_equal(trace,original['trace']) and np.array_equal(errors,original['body'])
                            and summary==json.loads(str(original['summary'])),'Restart mismatch')
            print(key,summary['stop'],summary['end'],summary['peak'],flush=True)
            path = folder/(key+'.npz')
            with path.open('xb') as fp:
                np.savez_compressed(fp,trace=trace,errors=errors,lines=lines,
                                    summary=json.dumps(summary,allow_nan=False))
            hashes[key] = sha256(path.read_bytes()).hexdigest()
    require(pin==sources(),'Source drift')
    with (folder/'manifest.json').open('x',encoding='utf8') as fp:
        json.dump(dict(sources=pin,hashes=hashes,stateHash=previous['stateHash'],
                       radiusM=ctx[0].i21.a5b.drive.capstan_radius_m),fp,allow_nan=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('approach','folder'):
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    generate(args.approach,args.folder)

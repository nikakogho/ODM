"""Change only the simulated rise time in a pair of unoccupied interruption replays."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import floor_line as line

DT,PLAN,EVENT = line.DT,line.PLAN,line.EVENT
ROOT,require,read = line.restart.ROOT,line.require,line.restart.read
RAMPS = {'original':PLAN['ramp'],'faster':PLAN['ramp']/2}


def sources():
    hashes = line.sources()
    require(read(line.OUTPUT)['sources']==hashes,'Changed line study')
    return {**hashes,**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (line.OUTPUT,'scripts/floor_ramp_cases.py')}}


def run(ctx,m,snapshot,ramp):
    step = line.step.drive
    d = ctx[0].i21.a5b.drive
    rotor = d.output_inertia_kg_m2*snapshot['axis']['omega_rad_per_s']**2
    work = heat = dc = 0.
    errors = []

    def observe(context,axis,pull,capacity):
        nonlocal work,heat,dc
        new,diag,travel = step(context,axis,pull,capacity)
        p = diag['energy_port']
        work += 2*(pull-d.tail_tension_n)*travel
        heat += 2*(DT*(diag['motor_loss']+diag['esc_loss']+diag['gearbox_loss'])+p['brake_work_j'])
        dc += 2*DT*diag['dc_power']
        change = d.output_inertia_kg_m2*new.omega_rad_per_s**2-rotor
        errors.append(dc-heat-work-change)
        return new,diag,travel

    # Preserve the explicit integrator of the original interruption in both arms.
    with patch.object(line,'PLAN',dict(PLAN,ramp=ramp)),patch.object(line.step,'drive',observe):
        summary,trace,body = line.replay(ctx,m,snapshot,False)
    require(len(errors)==len(trace)-1 and np.isfinite(errors).all(),'Incomplete drive record')
    return summary,trace,body,np.asarray(errors)


def generate(state,folder):
    pin = sources()
    previous = read(line.OUTPUT)
    raw = state.read_bytes()
    record = json.loads(raw)
    require(sha256(raw).hexdigest()==previous['stateHash'] and record['sources']==line.restart.sources()
            and previous['plan']==PLAN and previous['eventS']==EVENT,'Different restart')
    folder.mkdir()
    ctx,m,_,_ = line.cases.replay.climb.initial(PLAN['kg'],PLAN['profile'])
    hashes = {}
    for label,ramp in RAMPS.items():
        summary,trace,body,drive = run(ctx,m,record['snapshot'],ramp)
        if label=='original':
            line.verify(summary,body,record)
            require(summary==previous['original'],'Control mismatch')
        print(label,summary['stop'],summary['end'],summary['peak'],max(abs(drive)),flush=True)
        filename = folder/(label+'.npz')
        with filename.open('xb') as f:
            np.savez_compressed(f,trace=trace,body=body,drive=drive,columns=line.cases.COLUMNS,
                                summary=json.dumps(summary,allow_nan=False))
        hashes[label] = sha256(filename.read_bytes()).hexdigest()
    require(pin==sources(),'Source drift')
    with (folder/'manifest.json').open('x',encoding='utf8') as f:
        json.dump(dict(sources=pin,stateHash=previous['stateHash'],hashes=hashes,ramps=RAMPS),
                  f,allow_nan=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('state','folder'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    generate(args.state,args.folder)

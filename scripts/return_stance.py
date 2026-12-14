"""Static comparison of the original and returned sole locations."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scipy.optimize import brentq

from scripts import landing_check as checks

drive,timed = checks.replay.drive,checks.replay.timed
slip,ROOT,read,require = drive.slip,checks.ROOT,checks.read,checks.require
OUTPUT = 'project/return-stance.json'


def sources():
    identity = checks.sources()
    require(read(checks.OUTPUT)['sources']==identity,'Changed contact observations')
    require(read(checks.replay.OUTPUT)['sources']==checks.replay.sources(),'Changed drive replay')
    return {**identity,**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (checks.OUTPUT,checks.replay.OUTPUT,'scripts/return_stance.py')}}


def compare(m,cfg,r):
    tail = cfg['drive']['tail_tension_n']
    initial,start = drive.standing(m,cfg,tail)
    anchor = timed.path.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0]
    dx = anchor[0]-cfg['geometry']['left_eye_lower_local_m'][0]
    p = {k:initial[k]+v for k,v in zip(('y','z','lower','upper'),r['positionChange'],strict=True)}
    initial_s = slip.location(m,initial)
    final_s = slip.location(m,dict(p,mode='rear'))
    require(p['lower']<=m.flat+1e-9 and abs(1000*(final_s-initial_s)-r['observation']['edgeShiftMm'][0])<1e-6,
            'Check the returning support edge')
    def at(location):
        targets = slip.targets(m,location)
        def trial(f):
            pose = slip.fixed.balance(m,f,targets)
            return pose,drive.prior.equal.line.measure(m,pose,f,cfg['cable'],dx)
        f = brentq(lambda x:trial(x)[1][1]-tail,0.,.2)
        pose,(length,pull,chord) = trial(f)
        zero,(loose,_,_) = trial(0.)
        for q in (pose,zero):
            require(abs(q['horizontal'])<=r['mu']*q['ground'] and abs(q['pitch'])<1e-6,
                    'Inadmissible stance')
        require(abs(pull-tail)<1e-5 and abs(slip.location(m,pose)-location)<1e-9,'Equilibrium error')
        return dict(edge=pose['mode'],floorN=pose['ground'],horizontalN=pose['horizontal'],
                    paidMm=1000*length,chordMm=1000*chord,zeroMm=1000*loose)
    before,after = at(initial_s),at(final_s)
    require(abs(before['paidMm']-1000*start)<1e-6,'Original equilibrium changed')
    return dict(kg=m.kg,dt=r['dt'],shiftMm=(final_s-initial_s)*1000,before=before,after=after,
                lengthDifferenceMm=before['paidMm']-after['paidMm'],
                excessAtZeroMm=before['paidMm']-after['zeroMm'])


def report():
    identity = sources()
    models = {r['kg']:timed.path.pitch.Model(**r['model']) for r in read(timed.path.OUTPUT)['cases']
              if r['profile']=='middle'}
    with timed.h.run.replay.inputs() as dirs:
        cfg = {k:timed.h.config(dirs['reference'],k,.001) for k in models}
    return dict(sources=identity,cases=[compare(models[r['kg']],cfg[r['kg']],r)
                                      for r in read(checks.OUTPUT)['runs']])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')

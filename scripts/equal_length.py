"""Find distinct quasistatic support states at the same final zero-speed paid length."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from scipy.optimize import brentq

from scripts import entry_length as line

path,study,read,ROOT,require = line.path,line.study,line.read,line.ROOT,line.require
slip = study.slip
OUTPUT = 'project/equal-length.json'


def sources():
    require(line.sources()==read(line.OUTPUT)['sources'],'Changed length replay')
    return {**line.sources(),line.OUTPUT:sha256((ROOT/line.OUTPUT).read_bytes()).hexdigest(),
            'scripts/equal_length.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def duplicate(m,mu,n,cfg,ref):
    anchor = path.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0]
    require(tuple(anchor[1:])==tuple(m.anchor),'Moved endpoints')
    dx = anchor[0]-cfg['geometry']['left_eye_lower_local_m'][0]
    def measure(q,f):
        return line.measure(m,q,f,cfg['cable'],dx)
    rows = list(slip.solve(m,mu,n))
    sizes = [measure(q,i/n) for i,q in enumerate(rows)]
    require(line.stats(sizes)==ref,'Different length trace')
    goal,force,chord = sizes[-1]
    # Find the first downward crossing of the eventual release length.
    # Advance from the previous sticking or slipping state for every trial.
    bracket = next((i for i in range(1,n) if sizes[i][0]<goal-1e-10),None)
    if bracket is None:
        return None
    i = bracket
    while sizes[i-1][0]<goal:
        i -= 1
    def point(f):
        q = slip.advance(m,f,mu,rows[i-1]['s'])
        return q,measure(q,f)
    f = brentq(lambda t:point(t)[1][0]-goal,(i-1)/n,i/n,xtol=1e-13)
    q,(length,tension,span) = point(f)
    require(abs(length-goal)<1e-10 and q['ground']>0 and tension<force,'Invalid crossing')
    return dict(fraction=f,edge=q['mode'],firstSlip=next(j/n for j,x in enumerate(rows) if x['direction']),
                floorN=q['ground'],earlierN=tension,finalN=force,paidMm=goal*1000,
                chordDifferenceMm=(chord-span)*1000,footDifferenceMm=1000*(rows[-1]['s']-q['s']),
                errorMm=abs(length-goal)*1000)


def compare(args):
    m,cfg,r = args
    coarse,fine = [duplicate(m,r['mu'],n,cfg,r[k]) for n,k in zip(study.STEPS,('coarse','fine'))]
    return dict(kg=m.kg,profile=r['profile'],mu=r['mu'],coarse=coarse,fine=fine)


def report():
    identity = sources()
    models = {(r['kg'],r['profile']):path.pitch.Model(**r['model']) for r in read(path.OUTPUT)['cases']}
    with line.h.run.replay.inputs() as dirs:
        configs = {k:line.h.config(dirs['reference'],k,.001) for k in (60,90,120)}
    jobs = [(models[r['kg'],r['profile']],configs[r['kg']],r) for r in read(line.OUTPUT)['cases']]
    with ProcessPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(compare,jobs,timeout=600))
    require(identity==sources(),'Changed inputs')
    return dict(sources=identity,cases=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')

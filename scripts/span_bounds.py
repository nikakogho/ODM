"""Necessary pitch balance at each archived pose with total normal force fixed."""
from hashlib import sha256
import json
from pathlib import Path

from scripts import span_disturbance as study

ROOT = study.ROOT
STUDY = ROOT/'work/span-bounds-v1'
REPLAY = ROOT/'project/span-replay.json'
EPS = .001


def demand(frame, change, law):
    bottom,top = frame['low_n'],frame['high_n']
    total = bottom+top
    y = frame['com'][1]
    lo,hi = (frame[k][1]-y for k in ('low_contact','high_contact'))
    nominal = bottom*lo+top*hi
    wanted = nominal+change
    gate = law['contact_half_height']*study.nominal.LIMITS['maximum_utilization']
    cap = law['normal_capacity']*study.nominal.LIMITS['maximum_utilization']/2
    if not (lo<hi and min(bottom,top)>0 and max(bottom,top)<=cap
            and abs(total-frame['wall_n'])<2e-6
            and abs(nominal-total*(frame['cop'][1]-y))<1e-5):
        raise ValueError('Inconsistent replay')
    def gap(share):
        floor = max(total*share,total-cap)
        # Maximize and minimize height-weighted force. One endpoint carries the floor.
        return max((total-floor)*lo+floor*hi-wanted,wanted-(floor*lo+(total-floor)*hi),0.)
    return dict(split=gap(study.nominal.LIMITS['minimum_row_share']),unloaded=gap(0.),
                height=max(0.,abs(wanted)-total*gate))


def analyze(run,sign,law):
    kg = run['person_kg']
    amplitude = sign*kg*study.GRAVITY*study.PLAN['equivalent_offset_m']
    steps = [(f['t'],demand(f,amplitude*study.wave(f['t']),law)) for f in run['frames']]
    row = dict(kg=kg,sign=sign,frames=len(steps))
    for k in steps[0][1]:
        excess = [(t,r[k]) for t,r in steps if r[k]>EPS]
        if excess and sign==0:
            raise ValueError('Baseline violates a necessary condition')
        peak_t,peak = max(excess,key=lambda x:x[1],default=(None,0.))
        row[k] = dict(count=len(excess),first_s=excess[0][0] if excess else None,
                      peak_s=peak_t,maximum_deficit_Nm=peak)
    return row


def report():
    paths = [REPLAY,STUDY/'protocol.json',study.STUDY/'protocol.json',study.rows.FIXTURE,
             study.nominal.PROTOCOL, ROOT/study.span_replay.SCENARIO,Path(__file__),Path(study.__file__)]
    hashes = {p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in paths}
    if hashes['project/span-replay.json']!='eda0b779fe8bd036f768355a6f8336d9b905f209862f6692adf2c1876e98d4c1':
        raise ValueError('Changed replay')
    runs = json.loads(REPLAY.read_bytes())['runs']
    law = study.span_replay.contact_law()
    return dict(hashes=hashes,tolerance_Nm=EPS,scope=__doc__,
                cases=[analyze(r,sign,law) for r in runs for sign in (0,-1,1)])


if __name__=='__main__':
    with (STUDY/'summary.json').open('x',encoding='utf-8',newline='\n') as out:
        print(json.dumps(report(),indent=2,allow_nan=False),file=out)

"""Check the lower virtual ceiling on a half-step grid, preserving any time limit."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import lower_stop_fine_cases as fine

read,require,ROOT,run = fine.read,fine.require,fine.ROOT,fine.run
cap = run.cap
OUTPUT = 'project/lower-stop-fine.json'


def sources():
    return {**fine.sources(),'scripts/lower_stop_fine.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def timeout(path,archive,hashes,dt):
    packet = read(path)
    raw = packet['raw']
    frames = raw['frames']
    old = read(archive/'fine'/'loss'/path.name)['raw']
    base, = [r for r in read(cap.loss.OUTPUT)['rows'] if r['kg']==120 and r['dt']==dt]
    event = base['triggerS']
    before = [f for f in frames if f['elapsed_s']<event]
    require(packet['hashes']==hashes and packet['sources']==cap.loss.extra.sources()
            and packet['plan']==cap.loss.cases.PLAN and raw['dt_s']==dt
            and raw['failure']=='TimeoutError: 10 minute case budget'
            and raw['last_tick']==frames[-1]['tick'] and raw['fault_time_s']==event
            and raw['inputs']==old['inputs'] and raw['initialization']==old['initialization']
            and cap.loss.low.DIGEST(old['frames'])==base['framesHash'] and before
            and before==old['frames'][:len(before)],'Unmatched incomplete result')
    return dict(failure=raw['failure'],lastTick=raw['last_tick'],endS=frames[-1]['elapsed_s'],
                triggerS=event,matchedPreEvent=len(before),framesHash=cap.loss.low.DIGEST(frames),
                dropMm=None,passed=False)


def report(folder,archive,previous):
    pin = sources()
    hashes,_,_ = cap.energy.cases.runs.inputs()
    dt = run.STEP/2
    path = folder/'loss'/'120-0-125.json'
    raw = read(path)['raw']
    first = read(fine.lower.OUTPUT)['intervention']
    data = dict(sources=pin,dt=dt,limitNm=run.LIMIT,elapsedS=raw['elapsed_s'],timeout=None,
                row=None,pair=None,gridAgreement=None,hardwareVerified=None)
    if not raw['execution_completed']:
        data['timeout'] = timeout(path,archive,hashes,dt)
    else:
        require(read(folder/'experiment.json')==dict(dt=dt,limitNm=run.LIMIT,sources=fine.sources()),
                'Check experiment identity')
        with patch.object(run.replay,'LIMIT',run.LIMIT):
            low,a = cap.measure(previous,archive,run.STEP,hashes)
            high,b = cap.measure(folder,archive,dt,hashes)
        require({k:v for k,v in low.items() if k!='plot'}==first,'Different first grid')
        pair = cap.loss.compare(low,high,a,b)
        data.update(row={k:v for k,v in high.items() if k!='plot'},pair=pair,
                    gridAgreement=pair['passed'])
    require(sources()==pin,'Changed sources')
    return data


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('folder','archive','previous','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder,args.archive,args.previous)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')

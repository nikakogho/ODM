"""Compare controller-rate floor samples to the event observed every solver tick."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_sample_cases as cases, nine_delay as delay

read, require, ROOT = cases.read, cases.require, cases.ROOT
OUTPUT = 'project/nine-sample.json'


def sources():
    pin = cases.sources()
    for k,v in delay.sources().items():
        require(pin.setdefault(k,v)==v,'Conflicting solver input '+k)
    return {**pin, 'scripts/nine_sample.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def phase_ticks(start, loads, stride):
    """Shift only the observation clock. Absolute tick zero is the default phase."""
    require(stride>0 and loads and loads[0]>0, 'Missing first load')
    ticks = [None]*stride
    for i,force in enumerate(loads,start):
        if force>0 and ticks[i%stride] is None:
            ticks[i%stride] = i
    return ticks


def row(folder,archive,kg,dt):
    dest = cases.base.path(folder,kg,'slower')
    raw = (dest/f'sample-{round(dt*1e6)}.json').read_bytes()
    sample = json.loads(raw)
    require(set(sample)=={'tick','loadN'}, 'No sampled load')
    control,_,out = delay.comparison(folder,archive,kg,dt,sample_tick=sample['tick'])
    stride = round(cases.PERIOD/dt)
    first = round(control['trigger']['contactS']/dt)
    loads = control['landingLoadsN']
    ticks = phase_ticks(first,loads,stride)
    require(ticks[0]==sample['tick'] and sample['loadN']==loads[ticks[0]-first],
            'First positive controller observation differs from control')
    require(round(out['trigger']['commandS']/dt)==ticks[0]+stride,
            'Feedback did not reach next controller tick')
    gap = control['summary']['gaps'][0][0]
    require(first<gap and gap-first==loads.index(0.), 'Inconsistent first interruption')
    caught = sum(t is not None and t<gap for t in ticks)
    return dict(out,sample=sample,phaseTicks=ticks,missedFirst=ticks[0]>=gap,
                sampleHash=sha256(raw).hexdigest(),firstBurstPhases=caught)


def report(folder,archive):
    pin = sources()
    require(read(folder/'identity.json')==cases.sources(),'Changed observation run')
    rows = [row(folder,archive,kg,dt) for kg in cases.base.MODELS for dt in cases.base.STEPS]
    require(pin==sources() and len(rows)==4,'Incomplete sample run')
    return dict(sources=pin,periodS=cases.PERIOD,shape='short',rows=rows,
                availableSignal=None,pricedDrive=None,physicalFit=None,rangeValidated=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--archive',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report(args.folder,args.archive)
    with args.output.open('x',encoding='utf8',newline='\n') as out:
        json.dump(data,out,allow_nan=False,indent=2)
        out.write('\n')

"""Compare predicted balance and full moving returns under a biased sole reading."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_bias_sweep as sweep

s,b,f,require = sweep.s,sweep.b,sweep.f,sweep.require
cases = sweep.cases
recovery = cases.recovery
OUTPUT = 'project/nine-bias.json'


def sources():
    k = 'scripts/nine_bias.py'
    return {**sweep.sources(),k:sha256((b.ROOT/k).read_bytes()).hexdigest()}


def key(pair,row):
    return pair['kg'],pair['shape'],pair['name'],row['dt']


def static_record(record,bias):
    sample, = [x for x in record['samples'] if x['biasMm']==bias]
    require(sample['selected'] is not None,'No unique confirmed prediction at tested bias')
    return sample['roots'][sample['selected']]


def compare(record,pair,row,baseline,folder):
    job = s.case(pair,row)
    earlier = recovery.balance.load(baseline,pair,row)
    ref = sweep.reference(pair,row)
    seen = ref['observation']
    require(seen['location']==record['locationM'],'Different reference position')
    target = static_record(record,0)['paidMm']
    require(abs(target-seen['estimateMm'])<1e-7,'Wrong zero')
    result = []
    for bias in (*cases.BIASES,0):
        if bias:
            path = f.filename(folder/str(bias),job)
            data = b.read(path)
            measured = data['observed']
            command = static_record(record,bias)['paidMm']
            require(dict(measured,estimateMm=seen['estimateMm'])==seen and
                    abs(measured['estimateMm']-command)<1e-7,'Different reading or incorrect bias')
            motion = recovery.summary(data,earlier,job)
            require(motion['prefixHash']==ref['measured']['prefixHash'],'Changed approach')
            digest = sha256(path.read_bytes()).hexdigest()
        else:
            motion = ref['measured']
            command = target
            digest = None
        result.append(dict(biasMm=bias,deltaMm=command-target,rawHash=digest,motion=motion))
    return sorted(result,key=lambda x:x['biasMm'])


def report(baseline,folder,scan):
    pin = sources()
    require(b.read(folder/'identity.json')=={k:v for k,v in pin.items() if k not in
            ('scripts/nine_bias.py','scripts/nine_bias_sweep.py')},'Changed motion input')
    study = b.read(scan)
    require(study['sources']=={k:v for k,v in pin.items() if k!='scripts/nine_bias.py'},'Changed sweep')
    rows = study['rows']
    expected = {key(pair,row):(pair,row) for pair,row in s.baselines()}
    require(len(rows)==len(expected)==8,'Missing observations')
    for record in rows:
        pair,row = expected.pop(tuple(record[k] for k in ('kg','shape','variant','dt')))
        require(tuple(x['biasMm'] for x in record['samples'])==sweep.GRID,'Changed sweep grid')
        record['motion'] = None
        if (pair['kg'],pair['name']) in cases.CASES:
            record['motion'] = compare(record,pair,row,baseline,folder)
            for r in record['motion']:
                m = r['motion']
                print(pair['kg'],row['dt'],r['biasMm'],r['deltaMm'],m['stop'],
                      [(m['load'] or {}).get(k) for k in ('minFraction','endFraction','endPullN')],
                      flush=True)
    require(not expected and sources()==pin,'Inputs changed')
    return dict(sources=pin,rows=rows,sensorAccuracyMm=None,validatedRange=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('baseline','folder','scan','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    data = report(args.baseline,args.folder,args.scan)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')

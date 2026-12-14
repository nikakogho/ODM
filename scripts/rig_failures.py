"""Locate wrap intersections and isolate the iteration sensitivity of the two hip panels."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import rig_population as prior

replay, ROOT = prior.replay, prior.ROOT
REFERENCE = ROOT/'project/rig-population.json'
JS = Path(__file__).with_suffix('.js')
SWEEPS = (48,0,12,96)
HIPS = ('L hip','R hip')
FLAGS = ('body','self','other','degenerate')


def sources():
    return {**prior.sources(), **{f.relative_to(ROOT).as_posix():sha256(f.read_bytes()).hexdigest()
                                 for f in (Path(__file__),JS,REFERENCE)}}


def batch(chunk):
    data = dict(frames=[v for _,_,v in chunk],options=replay.OPTIONS,sweeps=SWEEPS)
    proc = subprocess.run(['node',str(JS)], input=json.dumps(data,allow_nan=False),
                          text=True,capture_output=True,timeout=360)
    if proc.returncode:
        raise ValueError(proc.stderr[:500])
    result = json.loads(proc.stdout)
    if any(len(v)!=len(chunk) or any(len(r)!=len(SWEEPS) for r in v) for v in result.values()):
        raise ValueError('Incomplete sample')
    return result


def match(rows, ref):
    if len(rows)!=ref['n']:
        raise ValueError('Sample count changed')
    for key in FLAGS:
        if sum(bool(v[key]) for v in rows)!=ref[key]:
            raise ValueError('Prior intersections changed at '+key)
    for name, region in ref['regions'].items():
        for key in ('body','self','other'):
            if sum(name in v[key] for v in rows)!=region[key]:
                raise ValueError('Prior intersection count changed for '+name)


def counts(rows, names):
    details = {}
    for name in names:
        targets = Counter(part for row in rows for part in row['targets'].get(name,[]))
        details[name] = dict(body=sum(name in v['body'] for v in rows),
                             self=sum(name in v['self'] for v in rows),targets=dict(sorted(targets.items())))
    groups = {k:{i for i,row in enumerate(rows) if set(row[k]).intersection(names)}
              for k in ('body','self','other')}
    b,f = groups['body'],groups['self']
    return dict(n=len(rows),body=len(b),self=len(f),both=len(b&f),either=len(b|f),
                other=len(groups['other']),degenerate=sum(bool(row['degenerate']) for row in rows),
                panels=details)


def paired(old,new,names=HIPS):
    def state(row):
        return bool(set(names).intersection(row['body']+row['self']))
    a = {i for i,row in enumerate(old) if state(row)}
    b = {i for i,row in enumerate(new) if state(row)}
    return dict(retained=len(a&b),resolved=len(a-b),added=len(b-a))


def aggregate(records):
    base = [r[0] for r in records]
    result = {}
    for i,n in enumerate(SWEEPS):
        rows = [r[i] for r in records]
        result[str(n)] = dict(**counts(rows,HIPS),vs48=paired(base,rows),
                              maxHipElongation=round(max(v['elongation'] for v in rows),6),
                              maxHipShortening=round(max(v['shortening'] for v in rows),6))
    return result


def report():
    hashes = sources()
    old = json.loads(REFERENCE.read_bytes())
    ids = [p['id'] for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
    counts_by_clip,samples = replay.sample()
    if (len(samples)!=662 or len(ids)!=13 or ids!=list(old['byProfile']) or old['layout']!='wrap'
            or old['counts']!=counts_by_clip or old['stride']!=replay.STRIDE or old['start']!=0
            or old['recordings']!=replay.rig.source.PLAN['files'] or old['options']!=replay.OPTIONS
            or replay.OPTIONS['iterations']!=SWEEPS[0]):
        raise ValueError('Changed original settings or inputs')
    print('8,606 cases, three workers, 48 primary and three hip comparisons',flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        pieces = list(pool.map(batch,[samples[i::3] for i in range(3)]))
    if any(list(piece)!=ids for piece in pieces):
        raise ValueError('Missing profile')
    records,clips = [],{k:[] for k in counts_by_clip}
    for key in ids:
        series = [pieces[i%3][key][i//3] for i in range(len(samples))]
        match([r[0] for r in series],old['byProfile'][key])
        records.extend(series)
        for (clip,_,_),row in zip(samples,series,strict=True):
            clips[clip].append(row)
    base = [r[0] for r in records]
    match(base,old['overall'])
    for key,seq in clips.items():
        match([r[0] for r in seq],old['byRecording'][key])
    if hashes!=sources():
        raise ValueError('Sources changed')
    names = list(old['overall']['regions'])
    return dict(scope=__doc__,hashes=hashes,options=replay.OPTIONS,layout='wrap',counts=counts_by_clip,
                primary=counts(base,names),front=counts(base,('L front','R front')),hips=aggregate(records),
                hipsByClip={key:aggregate(seq) for key,seq in clips.items()})


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output required')
    data = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(data,file=stream)

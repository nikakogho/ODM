"""Bound obstructions at fixed wrists for all elbow angles in the drawing."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import nine_elbow as prev

b,require = prev.b,prev.require
JS = 'scripts/nine_wrist.js'
OUTPUT = 'project/nine-wrist.json'


def sources():
    pin = prev.sources()
    require(pin==b.read(prev.OUTPUT)['sources'],'Changed elbow study')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (prev.OUTPUT,JS,'scripts/nine_wrist.py')}}


def verify(case,trial):
    # Cross-check using the distance between joints instead of the elbow vector.
    for r in case['runs']:
        wrist = np.array(r['wrist'])
        n = np.array(r['shoulder'])-wrist
        span = np.linalg.norm(n)
        scale = r['h']/30
        n /= span
        fore,upper = 104*scale,112*scale
        c = (span**2+fore**2-upper**2)/(2*span*fore)
        s = np.sqrt(1-c*c)
        require(abs(r['c']-c)+abs(r['s']-s)<1e-8,'Wrong elbow circle')
        for ev in r['evidence']:
            require(case['branch']==trial['branch']==0 and ev['name'] in ('upper','upperProjected')
                    and ev['side']=='L','Review new obstruction')
            start,end = trial['segments'][4]
            if ev['name']=='upperProjected':
                end = trial['f']['contacts'][2]
            t = ev['i']/512
            point = np.array(trial['f']['upper'])@((1-t)*np.array(start)+t*np.array(end))
            require(0<=t<=1 and np.linalg.norm(point-ev['point'])<1e-7,'Outside segment')
            offset = point-wrist
            a = c*(offset@n)
            spread = s*np.linalg.norm(np.cross(n,offset))
            low,high = a-spread,a+spread
            radial = np.sqrt(max(0.,offset@offset-low**2))
            margin = min(low,r['h']-high,r['r']-radial)
            require(margin>1e-5 and abs(margin-ev['margin'])<1e-7,'Invalid continuous bound')


def report(folder):
    pin = sources()
    manifest = b.read(folder/'identity.json')
    require(manifest['sources']==prev.inputs.sources(),'Changed pose data')
    rows = []
    for row in b.read(prev.OUTPUT)['rows']:
        if all(not x or x['rigid'] is not None for g in row['groups']
               for c in g['cases'] for x in c['trials']):
            continue
        name = f"{row['shape']}-{row['kg']}.json"
        raw = (folder/name).read_bytes()
        require(sha256(raw).hexdigest()==manifest['files'][name],'Changed geometry')
        payload = json.loads(raw)
        results = json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,timeout=240,
            input=json.dumps(dict(row=row,payload=payload),allow_nan=False),text=True))
        for case in results:
            verify(case,payload['chosen'][0])
            case['both'] = all({e['name'] for e in r['evidence']}=={'upper','upperProjected'}
                               for r in case['runs'])
        rows.extend(results)
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,rows=rows,both=sum(x['both'] for x in rows),anatomicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
    print(data['both'],len(data['rows']))

"""Does changing the wrist estimate remove the earlier continuous obstruction?"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_wrist as wrist, nine_grip_cases as cases

b,require = cases.b,cases.require
OUTPUT = 'project/nine-midpoint.json'


def sources():
    pin = wrist.sources()
    require(pin==b.read(wrist.OUTPUT)['sources'],'Changed wrist bound')
    grip = cases.sources()
    require(all(pin.get(k,v)==v for k,v in grip.items()),'Conflicting source revisions')
    return {**pin,**grip,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                   for k in (wrist.OUTPUT,'scripts/nine_midpoint.py')}}


def compute(folder):
    pin = sources()
    manifest = b.read(folder/'identity.json')
    require(manifest['sources']==wrist.prev.inputs.sources(),'Changed selections')
    groups = cases.prior.inputs()[2]
    cases.augment(groups)
    group, = [g for g in groups if g['label']=='firstSingle']
    poses = {p['index']:p for p in group['rows']}
    prior = b.read(wrist.OUTPUT)['rows']
    controls = b.read(wrist.prev.OUTPUT)['rows']
    rows = []
    for kg in (60,90,120):
        file = f'short-{kg}.json'
        raw = (folder/file).read_bytes()
        require(sha256(raw).hexdigest()==manifest['files'][file],'Changed earlier selections')
        payload = json.loads(raw)
        row, = [r for r in controls if r['kg']==kg and r['shape']=='short']
        selected, = [g for g in payload['selected'] if g['label']=='firstSingle']
        for item in selected['blocked']:
            source = poses[item['index']]
            require(source['pose']==item['pose'],'Wrong pose')
            for key,side in (('left','L'),('right','R')):
                item['pose'][key]['lowerArm'] = source['fore'][side]
        result = json.loads(subprocess.check_output(['node',wrist.JS],cwd=b.ROOT,text=True,timeout=240,
                input=json.dumps(dict(row=row,payload=payload),allow_nan=False)))
        for case in result:
            before, = [p for p in prior if all(p[k]==case[k] for k in
                        ('kg','shape','branch','group','index','side'))]
            wrist.verify(case,payload['chosen'][0])
            case['before'] = before['both']
            case['flagged'] = poses[case['index']]['flag']
            case['both'] = all({e['name'] for e in r['evidence']}=={'upper','upperProjected'}
                               for r in case['runs'])
            shift = []
            for a,z in zip(before['runs'],case['runs'],strict=True):
                require(a['mesh']==z['mesh'] and a['shoulder']==z['shoulder'],'Changed shoulder')
                shift.append(float(np.linalg.norm(np.array(a['wrist'])-z['wrist'])))
            require(max(shift)-min(shift)<1e-7,'Mesh changed wrist')
            case['shiftMm'] = shift[0]
            rows.append(case)
    require(len(rows)==len(prior) and sources()==pin,'Incomplete comparison')
    return dict(sources=pin,rows=rows,retained=sum(x['before'] and x['both'] for x in rows),
                gripVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = compute(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
    print('Remaining from original',data['retained'],'total',sum(x['both'] for x in data['rows']))

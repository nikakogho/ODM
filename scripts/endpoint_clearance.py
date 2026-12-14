"""Compare drawn and simulated line ends on exactly the same waist scenes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

import numpy as np

from scripts import waist_route as w, rear_start as s

READ, ROOT = s.READ, s.ROOT
OUTPUT = 'project/endpoint-clearance.json'


def sources():
    if READ(s.OUTPUT)['sources']!=s.sources() or READ(w.OUTPUT)['sources']!=w.sources():
        raise ValueError('Changed inputs')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            [s.OUTPUT,w.OUTPUT,'scripts/endpoint_clearance.py']}


def endpoints():
    limits = READ(s.OUTPUT)['limits']
    ends = 1000*np.array(limits['60']['ends'])
    np.testing.assert_allclose(ends,1000*np.array(limits['120']['ends']),rtol=0,atol=1e-8)
    return ends


def pairs(original,raised):
    ends = endpoints()
    before = w.reach.controls
    def both(data,mask,basis,geometry,prior,rows,kg):
        eyes,centres,wall = geometry
        np.testing.assert_allclose(np.linalg.norm(ends-centres,axis=1),100,atol=1e-7,rtol=0)
        keep = before(data,mask,basis,geometry,prior,rows,kg)
        # Keep the original pull points in both drawings, only change the free line.
        for row,offset in zip(rows,(ends-centres)@basis,strict=True):
            c = row['cases'][kg]
            row.setdefault('actual',{})[kg] = dict(c,anchors=(np.array(c['anchors'])+offset).tolist())
        return keep
    with patch.object(w.reach,'controls',both):
        rows, standing, meta, coverage = w.sample(original,raised)
    for row in rows:
        actual = row.pop('actual')
        for kg in list(row['cases']):
            row['cases'][kg+'a'] = actual[kg]
    for kg in meta:
        eyes, centres, _ = w.line.starts(int(kg),original,raised)
        c = standing[kg]
        standing[kg+'a'] = dict(c,anchors=(ends-eyes[0].mean(0)).tolist())
    return rows,standing,meta,coverage


def compare(table,kg,meta,prior):
    if w.analyze(table,kg,meta,True)!=prior:
        raise ValueError('Unmatched original')
    choices = [w.WIDTHS.index(0)]+list(range(len(w.WIDTHS),len(w.WIDTHS)+len(w.REAR)))
    def read(key):
        return np.array([[row[key] for row in t['frames'] if key in row]
                        for t in table.values()])[:,:,:,choices]
    old,actual = read(kg),read(kg+'a')
    if not np.array_equal((old&w.WALL),(actual&w.WALL)):
        raise ValueError('Wall selection changed')
    if not np.array_equal(old&3,actual&3):
        raise ValueError('Link or rise changed')
    valid = ((old&w.WALL)==0).all((2,3))
    if valid.sum()!=prior['scenes']:
        raise ValueError('Unmatched coverage')
    rows = []
    for i,choice in enumerate(choices):
        a,b = old[:,:,:,i],actual[:,:,:,i]
        def count(mask):
            return int((valid & mask).sum())
        def crosses(flags,bit=7):
            return ((flags&bit)!=0).any(2)
        x,y = crosses(a),crosses(b)
        if count(x)!=prior['rows'][i]['anyModel']:
            raise ValueError('Wrong control')
        standing = [t['rest'][kg+'a'][0][choice] for t in table.values()]
        if any(v&w.WALL for v in standing):
            raise ValueError('Invalid standing scene')
        rows.append(dict(rearMm=prior['rows'][i]['rearDepth'],standing=sum(bool(v) for v in standing),
            before=count(x),after=count(y),added=count(y&~x),removed=count(x&~y),
            beforeFree=count(crosses(a,4)),free=count(crosses(b,4)),
            freeAdded=count(crosses(b,4)&~crosses(a,4)),freeRemoved=count(crosses(a,4)&~crosses(b,4)),
            link=count(crosses(b,1)),rise=count(crosses(b,2)),
            linkForearm=count(crosses(b,8192)),onlyLink=count(y&~crosses(b,6)),
            anyForearm=count(crosses(b,8)),profilesWithFree=int((valid&crosses(b,4)).any(1).sum())))
    return dict(scenes=count(True),frames=int(valid.any(0).sum()),rows=rows)


def report(original,raised):
    identity = sources()
    rows,standing,meta,coverage = pairs(original,raised)
    prior = READ(w.OUTPUT)
    if coverage != prior['coverage']:
        raise ValueError('Different input frames')
    payload = json.dumps(dict(rows=rows,standing=standing,widths=w.WIDTHS,rear=w.REAR,
                              resolution=prior['resolution']),allow_nan=False)
    raw = json.loads(subprocess.check_output(['node',w.JS],input=payload,cwd=ROOT,text=True))
    results = {k:compare(raw['table'],k,m,prior['rear'][k]) for k,m in meta.items()}
    if sources()!=identity:
        raise ValueError('Changed inputs during replay')
    return dict(sources=identity,cases=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original',required=True,type=Path)
    parser.add_argument('--raised',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report(args.original,args.raised)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')

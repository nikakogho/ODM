"""Replay geometric calculations with the force model's fixed line ends."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import endpoint_clearance as mesh, roll_response as roll, raised_response as raised

s, READ, ROOT = mesh.s, mesh.READ, mesh.ROOT
pull, turns = roll.pull, roll.pull.turns
pulse, common = raised.pulse, s.r.pc.prior
OUTPUT = 'project/endpoint-effects.json'


def sources():
    inputs = [mesh.OUTPUT,s.OUTPUT,'scripts/endpoint_effects.py','scripts/roll_response.py',
              'project/central-pull.json','project/turn-travel.json','project/shared-travel.json']
    if READ(mesh.OUTPUT)['sources']!=mesh.sources() or READ('project/central-pull.json')['sources']!=pull.sources():
        raise ValueError('Changed parent')
    return {key:sha256((ROOT/key).read_bytes()).hexdigest() for key in inputs}


def correct(raw, ends, centres):
    for f in raw['frames']:
        for k,side in enumerate(s.SIDES):
            line = f['lines'][side]
            if np.linalg.norm(line['anchor_m']-centres[k])>1e-9:
                raise ValueError('Moved fixture')
            line['anchor_m'] = ends[k].tolist()


def load(folder,row):
    name = f"{row['kg']}-{row['sign']}-{round(row['dt']*1e6)}.json"
    raw = READ(folder/name)['raw']
    for key in ['inputs','frames']:
        field = key.rstrip('s') if key=='inputs' else key
        if s.DIGEST(raw[key])!=row.get(field+'Hash',row.get(field+'_hash')):
            raise ValueError('Changed '+name)
    return raw


def motion(args,ends,centres):
    rows = []
    def key(r):
        return (r['kg'],r['sign'],r['dt'])
    ref = {key(x):x for x in READ('project/common-command.json')['rows']}
    for row in READ('project/roll-response.json')['rows']:
        raw = load(args.original,row)
        d = dict(kg=row['kg'],sign=row['sign'],dt=row['dt'])
        if roll.motion(raw)!=row['motion']:
            raise ValueError('Unmatched disturbance')
        if row['sign']:
            command = ref[key(row)]
            other = load(args.common,command)
            def aligned():
                return common.aligned_moments(other,raw,row['sign'],command['comparison']['throughS'])
            if aligned()!=command['comparison']['moments']:
                raise ValueError('Unmatched command')
            correct(other,ends,centres)
        correct(raw,ends,centres)
        d.update(motion=roll.motion(raw))
        if row['sign']:
            d.update(aligned=aligned())
        rows.append(d)
    return rows


def releases(args,ends,centres):
    table = []
    for changed,folder,source in [(False,args.pulse,pulse.OUTPUT),(True,args.raised,raised.OUTPUT)]:
        for row in READ(source)['rows']:
            if not row['sign']:
                continue
            raw = load(folder/row['mode'],row)
            stop = row['matched']['throughS'] if changed else row['endS']
            def measure():
                return pulse.after_release(dict(raw=raw),row['sign'],stop)
            old = row['matched']['moments'] if changed else row['afterRelease']
            if measure()!=old:
                raise ValueError('Different release')
            entry = {k:row[k] for k in ('kg','sign','dt','mode')}
            entry.update(raised=changed)
            if changed:
                if raised.coast(raw,row['sign'],row['endS'])!=row['coast']:
                    raise ValueError('Mismatch in momentum comparison')
            else:
                # Preserve the drawn lower-body offsets. Repoint forces at the true ends.
                frames = [raw['frames'][0]]+[f for f in raw['frames'] if 2.5<=f['elapsed_s']<stop]
                geo = s.r.geo
                a = list(geo.arrays(frames))
                a[1] = np.broadcast_to(ends,a[1].shape)
                entry['opposing'] = [int((geo.evaluate(a,row['sign'],h)[-1]<0).sum())
                                     for h in geo.HEIGHTS]
            correct(raw,ends,centres)
            entry['matched'] = measure()
            if changed:
                entry['coast'] = raised.coast(raw,row['sign'],row['endS'])
            table.append(entry)
    return table


def turn_checks(ends,centres):
    refs = turns.starts()
    for _,a,_,_ in refs.values():
        np.testing.assert_allclose(a,centres,atol=1e-6,rtol=0)
    fixed = {kg:(p,ends,c,z) for kg,(p,_,c,z) in refs.items()}
    prior = READ(turns.OUTPUT)
    if turns.report()!=prior:
        raise ValueError('Changed turn schedule')
    with patch.object(turns,'starts',lambda:fixed):
        updated = turns.report()
    if updated['matchedGroups']!=prior['matchedGroups']:
        raise ValueError('Changed matched set')
    sweeps = {k:[] for k in turns.VARIANTS}
    for _,_,_,group in turns.windows():
        for _,window in group:
            cases = {k:pull.registered(window,fixed,v) for k,v in turns.VARIANTS.items()}
            if any(c[2] for c in cases.values()):
                continue
            for k,(p,a,_,error) in cases.items():
                sweeps[k].append((error,pull.sweep(p,a)))
    moments = {}
    for k,result in sweeps.items():
        if np.median([r[0] for r in result]).round(4)!=updated['matched'][k]['errorMm']['median']:
            raise ValueError('Changed registration')
        moments[k] = pull.summarize([r[1] for r in result])
    compare = pull.compare
    def actual(eyes,anchors,loads):
        if np.max(abs(anchors-centres))>1e-6:
            raise ValueError('Different straight centres')
        return compare(eyes,np.broadcast_to(ends,anchors.shape),loads)
    if pull.straight()!=READ('project/central-pull.json')['straight']:
        raise ValueError('Different straight data')
    with patch.object(pull,'compare',actual):
        straight = pull.straight()
    return dict(matched=updated['matched'],audit=updated['audit'],moments=moments,straight=straight)


def verify(ends):
    checks = []
    for row in turns.archive.records():
        raw = READ(turns.archive.TRACES/row['trace_file'])
        turns.archive.verify_trace(raw,row)
        lines = [raw['frames'][0]['lines'][k] for k in s.SIDES]
        p = np.array([v['eye_m'] for v in lines])
        ray = ends-p
        force = (ray/np.linalg.norm(ray,axis=1)[:,None]).T@[v['tension_n'] for v in lines]
        error = abs(float(force[2])-raw['samples'][1]['wall_normal_n'])
        if error>.001:
            raise ValueError('Original wall balance mismatch')
        checks.append(dict(kg=row['kg'],wallErrorN=error))
    return checks


def report(args):
    hashes = sources()
    ends = mesh.endpoints()
    centres = turns.starts()[60][1]
    checks = verify(ends/1000)
    turns_data = turn_checks(ends,centres)
    rolls = motion(args,ends/1000,centres/1000)
    runs = releases(args,ends/1000,centres/1000)
    if sources()!=hashes:
        raise ValueError('Sources changed')
    return dict(sources=hashes,controls=checks,turns=turns_data,rolls=rolls,releases=runs,
                heights=s.r.geo.HEIGHTS)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['original','common','pulse','raised','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    result = report(args)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')

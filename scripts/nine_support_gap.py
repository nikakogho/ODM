"""Cross-index published arm failures and fit frames. No geometric transfer."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/nine-support-gap.json'


def events(rows):
    for row in rows:
        for group in row['results']:
            if group['label']=='firstB':
                continue  # Alternate waist reconstruction, excluded in the published comparison
            clip = {'firstA':'01_02','firstSingle':'01_02','second':'01_04'}[group['label']]
            for event in group['events']:
                yield (clip,event['index'],row['shape'],row['kg'],event['mode']),event


def report():
    pins = {}
    def read(name):
        path = 'project/nine-'+name+'.json'
        data = (ROOT/path).read_bytes()
        pins[path] = sha256(data).hexdigest()
        return json.loads(data)
    fit,flex = read('holdout-joint'),read('flex-hold')
    radius,levels,targets = read('radii'),read('levels'),read('both')
    poses = {(p['clip'],p['frame']) for p in fit['poses'] if p['clip']!='synthetic'}
    models = {(r['shape'],r['kg']) for r in flex['rows']}
    mesh, = [s for s in radius['studies'] if s['mesh']==64]
    if levels['radiusMm']!=10 or levels['links']!=radius['links'] or fit['lost']:
        raise ValueError('Changed sensitivity or nested fit cohorts')
    def spans(e):
        return [h for h in e['hits'] if h['gap']<=10 and radius['links'][h['i']]['bit'] in (4,8,16)]
    quarter = {k:spans(e) for k,e in events(mesh['rows']) if not e['wall'] and spans(e)}
    fixed = {k:spans(e) for k,e in events(targets['rows']) if e['status']=='support' and spans(e)}
    persistent = {k for k,e in events(levels['rows']) if k[4]==3 and
                  {s['level'] for s in e['seen'] if not s['wall'] and
                   any(radius['links'][h['i']]['bit']==8 and h['part']=='R hand'
                       for h in spans(s))}=={0,25,50,75,100}}
    def count(keys):
        frames = {k[:2] for k in keys}
        return dict(cases=len(keys),frames=len(frames),scheduledFrames=len(frames & poses),
                    scheduledCases=sum(k[:2] in poses for k in keys),
                    modelCases=sum(k[2:4] in models for k in keys),
                    bothKeys=sum(k[:2] in poses and k[2:4] in models for k in keys))
    modes = {label:count([k for k in quarter if k[4]==i]) for i,label in enumerate(radius['modes'])}
    overlap = []
    for k in sorted(quarter):
        if k[:2] in poses:
            overlap.append(dict(clip=k[0],frame=k[1],shape=k[2],kg=k[3],mode=radius['modes'][k[4]],
                                part=quarter[k][0]['part'],minGapMm=min(h['gap'] for h in quarter[k]),
                                persistentLower=k in persistent,heldHandsConflict=k in fixed,
                                flexModel=k[2:4] in models))
    return dict(sources=pins,recordedFrames=len(poses),quarterByMode=modes,
                persistentRightLower=count(persistent),scheduledQuarter=overlap,
                passBoundsCommonFilter={r['case']:[0,r['joint60']] for r in fit['rows']},
                gainBoundsCommonFilter=[0,fit['gained']],combinedPass=None,physicalFit=None)


if __name__=='__main__':
    with (ROOT/OUTPUT).open('x',encoding='utf8',newline='\n') as stream:
        json.dump(report(),stream,indent=2,allow_nan=False)
        stream.write('\n')

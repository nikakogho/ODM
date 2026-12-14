"""Compare stature-scaled and constant-size inert blocks on paired survey drawings."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import rig_profiles as rig

ROOT = rig.PROJECT.parent
JS = Path(__file__).with_suffix('.js')
LAYOUTS = ('pelvis','trunk','sides')
POSES = ('standing','rightStep')
METRICS = ('body','harness','any')
REFERENCE = 1728


def hashes():
    names = ('scripts/fixed_survey.py','scripts/fixed_survey.js','scripts/rig_profiles.py',
             'desk/carried.js','desk/rig-bands.js','desk/rig-panels.js','desk/rig-model.js',
             'project/rig-profiles.json','project/rig-poses.json')
    return {name:sha256((ROOT/name).read_bytes()).hexdigest() for name in names}


def batch(rows):
    request = [{k:r[k] for k in rig.MM} for r in rows]
    run = subprocess.run(['node',str(JS)],input=json.dumps(request,allow_nan=False),
                         text=True,capture_output=True,timeout=300)
    if run.returncode:
        raise ValueError(run.stderr[:500])
    scores = json.loads(run.stdout)
    if len(scores)!=len(rows):
        raise ValueError('Unmatched sample')
    for row,pair in zip(rows,scores,strict=True):
        if pair['standing']['pelvis']!=pair['standing']['trunk']:
            raise ValueError('Standing rear controls differ')
        for pose in POSES:
            for name in LAYOUTS:
                values = pair[pose][name]
                if row['stature']==REFERENCE and values['scaled']!=values['fixed']:
                    raise ValueError('Equal stature should give identical results')
                for record in values.values():
                    if (not all(type(record[k]) is bool for k in METRICS)
                            or record['any']!=(record['body'] or record['harness'])):
                        raise ValueError('Unexpected flags')
    return scores


def changes(before,after):
    if len(before)!=len(after):
        raise ValueError('Paired counts differ')
    both = sum(x and y for x,y in zip(before,after,strict=True))
    a,b = sum(before),sum(after)
    return dict(scaled=a,fixed=b,new=b-both,cleared=a-both,both=both,neither=len(before)-a-b+both)


def summarize(scores):
    if len(scores)<30:
        raise ValueError('Small reporting group')
    phases = {}
    for pose in (*POSES,'eitherPose'):
        selected = POSES if pose=='eitherPose' else [pose]
        phases[pose] = {}
        for layout in LAYOUTS:
            def values(mode,metric):
                return [any(v[q][layout][mode][metric] for q in selected) for v in scores]
            phases[pose][layout] = {k:changes(values('scaled',k),values('fixed',k)) for k in METRICS}
    return dict(n=len(scores),**phases)


def report():
    before = hashes()
    rows = rig.survey()
    if len(rows)!=5428 or rig.report(rows)!=json.loads((rig.PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Survey or reference profiles changed')
    print('Paired survey verified. Starting two workers.',flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        middle = len(rows)//2
        scores = [x for group in pool.map(batch,[rows[:middle],rows[middle:]]) for x in group]
    if before!=hashes():
        raise ValueError('Source files changed')
    groups = {'shorter':[], 'same':[], 'taller':[]}
    for r,case in zip(rows,scores,strict=True):
        h = r['stature']
        groups['shorter' if h<REFERENCE else 'taller' if h>REFERENCE else 'same'].append(case)
    # Merge a small exact-height bin into the upper group before reporting.
    if len(groups['same'])<30:
        groups['atOrAbove'] = groups.pop('same')+groups.pop('taller')
    return dict(scope=__doc__,hashes=before,survey_revision=rig.fit_study.REVISION,
                referenceStatureMm=REFERENCE,gap=10,shoulderDirection=-1,scaled='1',
                fixed='1728 / stature in mm',overall=summarize(scores),
                byStature={k:summarize(v) for k,v in groups.items()})


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output required')
    data = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(data,file=stream)

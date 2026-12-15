"""Measure shared chest rims and overlaps on the same four virtual entry trajectories."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import panel_chest as chest

ROOT, read, require, pilot = chest.ROOT, chest.read, chest.require, chest.pilot
OUTPUT = 'project/chest-entry.json'
JS = 'scripts/chest_entry.js'
METHODS = ('original','resampled','direct')
FIELDS = ('chest','beyond','belt')


def sources():
    require(chest.sources()==read(chest.OUTPUT)['sources'],'Check upright controls')
    files = [JS,'scripts/chest_entry.py',chest.OUTPUT,pilot.prior.OUTPUT,'desk/waist-rims.js',
             'desk/chest-rim.js','desk/belt-curve.js','scripts/rig_audit.js',
             'scripts/fixed_targets.js','scripts/path_menu.js']
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files}


def measure(tasks,runs):
    payload = json.dumps(dict(tasks=tasks,runs=runs),allow_nan=False)
    data = json.loads(subprocess.check_output(['node',JS],input=payload,cwd=ROOT,text=True,timeout=600))
    require(len(data)==len(tasks) and all(len(r['moving'])==len(runs) for r in data),'Dropped drawing')
    return data


def summarize(rows):
    result = {}
    for k in METHODS:
        scores = [r[k] for r in rows]
        result[k] = dict(meanPeak=float(np.mean([r['peak'] for r in scores])),
                         worstPeak=max(r['peak'] for r in scores),worstMm=max(r['peakMm'] for r in scores),
                         worstCommon=max(r['commonPeak'] for r in scores),
                         drawings={s:sum(r[s]>0 for r in scores) for s in FIELDS},
                         samples={s:sum(r[s] for r in scores) for s in FIELDS})
    for r in rows:
        for k in METHODS:
            require(0<=r[k]['beyond']<=r[k]['chest']<=121 and 0<=r[k]['belt']<=121,'Invalid counts')
        require(r['original']['peak']==r['original']['commonPeak'],'Changed denominator control')
        for key in ('peak','peakMm','commonPeak','belt'):
            require(r['original'][key]==r['resampled'][key],'Mesh-only score changed')
    pairs = {}
    for key in ('peak','peakMm','commonPeak'):
        changes = [r['direct'][key]-r['original'][key] for r in rows]
        pairs[key] = dict(improved=sum(x< -1e-6 for x in changes),worse=sum(x>1e-6 for x in changes),
                          minimum=min(changes),maximum=max(changes))
    for field in FIELDS:
        pairs[field] = dict(added=sum(r['direct'][field]>0 and not r['resampled'][field] for r in rows),
                            removed=sum(r['resampled'][field]>0 and not r['direct'][field] for r in rows))
    return dict(methods=result,paired=pairs)


def report():
    pin = sources()
    runs = [r for r in read(pilot.prior.OUTPUT)['runs'] if r['dt']==.00025]
    frames = [pilot.prior.project(r)[0] for r in runs]
    require(len(frames)==4 and all(len(f)==121 for f in frames),'Incomplete entry')
    survey = pilot.survey.survey()
    tasks = [{k:survey[i][k] for k in pilot.survey.rig.MM} for i in pilot.indices(len(survey))]
    require(len(tasks)==read(chest.OUTPUT)['drawings']==64,'Changed sample')
    with ThreadPoolExecutor(max_workers=8) as pool:
        groups = pool.map(lambda i:measure(tasks[i:i+8],frames),range(0,len(tasks),8),timeout=600)
        data = [row for batch in groups for row in batch]
    standing = {k:{s:sum(row['standing'][k][s] for row in data) for s in FIELDS} for k in METHODS}
    for k,m in [('original','standard'),('resampled','resampled')]:
        control = read(chest.OUTPUT)['cases'][m]['original']
        require(standing[k]['chest']==control['anyCross'] and standing[k]['beyond']==control['beyond'],
                'Changed upright crossings')
    cases = [dict(kg=r['kg'],profile=r['profile'],**summarize([x['moving'][i] for x in data]))
             for i,r in enumerate(runs)]
    any_motion = {k:{s:sum(any(case[k][s] for case in row['moving']) for row in data)
                     for s in FIELDS} for k in METHODS}
    drift = max(row['drift'] for row in data)
    require(drift<1e-7 and pin==sources(),'Changed inputs or rim mismatch')
    return dict(sources=pin,drawings=len(data),samplesPerReplay=121,gearKg=read(pilot.prior.OUTPUT)['gearKg'],
                maxRimMismatchUnits=drift,standing=standing,cases=cases,anyMotion=any_motion,
                fitVerified=None,freeEdgeMotion=None,materialStrain=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    text = json.dumps(report(),separators=(',',':'),allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')

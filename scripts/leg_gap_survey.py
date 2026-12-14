"""Pair two poses on dimension-only survey records. Export group counts."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess

from scripts import rig_coverage as coverage
from scripts.leg_drop import summarize

rig = coverage.rig
PROJECT = rig.PROJECT


def worker(records):
    rows = [{k:r[k] for k in rig.MM} for r in records]
    proc = subprocess.run(['node', str(Path(__file__).with_suffix('.js'))], timeout=300,
                          text=True, input=json.dumps(rows, allow_nan=False), capture_output=True)
    if proc.returncode:
        raise ValueError(proc.stderr[:500])
    results = json.loads(proc.stdout)
    if len(rows) != len(results):
        raise ValueError('Incomplete survey batch')
    return results


def paired(rows):
    if len(rows)<30:
        raise ValueError('Small subgroup')
    union = []
    for row in rows:
        union.append({key:{field:any(case[key][field] for case in row.values())
                           for field in ('harness','gear')} for key in row['standing']})
    out = summarize(union)
    for key in ('quarter','half'):
        out[key+'Matched']['vsFixed'] = summarize(union, reference=key)[key+'Matched']['harness']
    return out


def report():
    records = rig.survey()
    if len(records)!=5428 or rig.report(records)!=json.loads((PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Changed survey summaries')
    with ThreadPoolExecutor(max_workers=5) as pool:
        parts = pool.map(worker,[records[i:i+228] for i in range(0,len(records),228)])
        rows = [v for part in parts for v in part]
    prior = json.loads((PROJECT/'rig-coverage.json').read_bytes())
    old = prior['overall']
    poses = {k:summarize([r[k] for r in rows]) for k in ('standing','rightStep')}
    for k,table in poses.items():
        for field,old_key in [('harness','any'),('opposite','opposite'),('panelBody','body'),('anyBandBody','band')]:
            if table['current'][field]['total'] != old[k]['counts'][old_key]:
                raise ValueError('Prior pose counts changed')
    union = paired(rows)
    if union['current']['harness']['total']!=old['paired']['either']:
        raise ValueError('Changed pairings')
    by_mass = []
    for lo,hi in coverage.BANDS:
        subset = [r for rec,r in zip(records,rows,strict=True) if lo<=rec['mass']<=hi]
        by_mass.append(dict(minKg=lo/10, maxKgInclusive=hi/10, **paired(subset)))
    if sum(row['n'] for row in by_mass)!=len(records):
        raise ValueError('Missing records')
    for new,previous in zip(by_mass,prior['byMass'],strict=True):
        if new['n']!=previous['n'] or new['current']['harness']['total']!=previous['paired']['either']:
            raise ValueError('Changed mass group')
    return dict(surveyRevision=rig.fit_study.REVISION, **poses, either=union, byMass=by_mass)


if __name__=='__main__':
    (PROJECT/'leg-gap-survey.json').write_text(json.dumps(report(),indent=2,allow_nan=False)+'\n',
                                               encoding='utf-8',newline='\n')

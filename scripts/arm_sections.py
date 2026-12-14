"""Compare paired upper-arm drawing assumptions without exporting individual data."""
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import json
from pathlib import Path
from statistics import median
import subprocess

import numpy as np

from scripts import rig_profiles as rig
PROJECT = rig.PROJECT


def survey():
    records = []
    for label,(n,digest) in rig.fit_study.FILES.items():
        url = f"{rig.fit_study.MIRROR}/ANSUR%20II%20{label}%20Public.csv"
        with rig.urlopen(url,timeout=30) as source:
            raw = source.read()
        rig.fit_study.read_file(raw,n,digest)
        for r in csv.DictReader(io.StringIO(raw.decode('latin-1'))):
            if 600<=int(r['weightkg'])<=1200:
                records.append(dict(rig.measure(r),flexed=int(r['bicepscircumferenceflexed'])))
    if len(records)!=5428 or rig.report(records)!=json.loads((PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Changed survey')
    return records


def batch(rows,ratio,js=Path(__file__).with_suffix('.js')):
    items = [{k:r[k] for k in (*rig.MM,'flexed')} for r in rows]
    data = json.dumps(dict(rows=items,medianRatio=ratio),allow_nan=False)
    proc = subprocess.run(['node',str(js)],input=data,
                          text=True,capture_output=True,timeout=300)
    if proc.returncode:
        raise ValueError(proc.stderr[:500])
    results = json.loads(proc.stdout)
    if len(items)!=len(results):
        raise ValueError('Missing rows')
    return results


def paired(base,cases):
    return dict(added=sum(b['hit'] and not a['hit'] for a,b in zip(base,cases,strict=True)),
                cleared=sum(a['hit'] and not b['hit'] for a,b in zip(base,cases,strict=True)))


def summarize(rows):
    cells = {}
    for pose in ('closer','original','wider'):
        cell = cells[pose] = {}
        for size in ('original','relative','median','direct'):
            cases = [r[pose][size] for r in rows]
            cell[size] = dict(hits=sum(c['hit'] for c in cases),
                tapered=sum(c['taper'] for c in cases),
                taperAdded=sum(c['taper'] and not c['hit'] for c in cases),
                taperCleared=sum(c['hit'] and not c['taper'] for c in cases),
                inside=sum(c['inside'] is True for c in cases),
                missing=sum(c['inside'] is None for c in cases),
                hitsInside=sum(c['hit'] and c['inside'] is True for c in cases),
                hitsMissing=sum(c['hit'] and c['inside'] is None for c in cases),
                vsOriginalSize=paired([r[pose]['original'] for r in rows],cases),
                vsOriginalPose=paired([r['original'][size] for r in rows],cases))
    return cells


def percentiles(values):
    return dict(zip(('p10','median','p90'),np.percentile(values,[10,50,90]).round(5).tolist(),strict=True))


def report():
    records = survey()
    ratio = median(r['flexed']/r['stature'] for r in records)
    batches = [records[i:i+300] for i in range(0,len(records),300)]
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = [v for part in pool.map(lambda batch_rows:batch(batch_rows,ratio),batches) for v in part]
    cells = summarize(rows)
    old = json.loads((PROJECT/'chest-survey.json').read_bytes())
    if cells['original']['original']['hits']!=old['any']['original']:
        raise ValueError('Standing check changed')
    factors = [r['flexed']/v['model'] for r,v in zip(records,rows,strict=True)]
    return dict(n=len(records),surveyRevision=rig.fit_study.REVISION,
        modelMM=percentiles([v['model'] for v in rows]), flexedMM=percentiles([r['flexed'] for r in records]),
        ratio=percentiles(factors),smaller=sum(v<1 for v in factors),cells=cells,
        taperedOther={pose:{k:sum(r[pose+'Other'][k] for r in rows) for k in ('body','fold','degenerate')}
                      for pose in cells})


if __name__=='__main__':
    (PROJECT/'arm-sections.json').write_text(json.dumps(report(),indent=2,allow_nan=False)+'\n',
                                           encoding='utf-8',newline='\n')

"""Repeat the chest comparison under all twelve standing arm assumptions."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from statistics import median
from scripts import arm_sections as study


def report():
    records = study.survey()
    ratio = median(r['flexed']/r['stature'] for r in records)
    batches = [records[i:i+260] for i in range(0,len(records),260)]
    with ThreadPoolExecutor(max_workers=6) as pool:
        parts = pool.map(lambda rows:study.batch(rows,ratio,Path(__file__).with_suffix('.js')),batches)
        rows = [v for part in parts for v in part]
    prior = json.loads((study.PROJECT/'arm-sections.json').read_bytes())
    result = {}
    for pose,sizes in prior['cells'].items():
        result[pose] = {}
        for size,old in sizes.items():
            cases = [r[pose][size] for r in rows]
            if sum(c['tapered'] for c in cases)!=old['tapered']:
                raise ValueError('Earlier baseline changed')
            cell = result[pose][size] = {}
            for key in ('dip','trim'):
                pairs = [(c['tapered'],c[key]) for c in cases]
                cell[key] = dict(total=sum(b for a,b in pairs),added=pairs.count((False,True)),
                                 cleared=pairs.count((True,False)))
            cell['disagree'] = sum(c['dip']!=c['trim'] for c in cases)
    return dict(n=len(rows),cells=result)


if __name__=='__main__':
    (study.PROJECT/'chest-sizes.json').write_text(json.dumps(report(),indent=2)+'\n',
                                                  encoding='utf-8',newline='\n')

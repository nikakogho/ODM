"""Conservative joint packing screen for the original front envelope."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_height as height

c = height.c
JS = 'scripts/nine_stagger.js'
OUTPUT = 'project/nine-stagger.json'


def sources():
    pin = height.sources()
    c.require(pin == c.read(height.OUTPUT)['sources'], 'Changed height study')
    paths = (JS, 'scripts/nine_stagger.py', height.OUTPUT)
    return {**pin, **{k:sha256((c.ROOT/k).read_bytes()).hexdigest() for k in paths}}


def inputs():
    first, other, _, _, poses = c.run.first.batches.frames()
    _, second, frames, _ = c.run.second.inputs()
    old = c.run.evaluate(poses)[0]
    prev = c.run.evaluate(frames)[0]
    selected = [i for i in range(len(first)) if any(any(old['short',n][i+off].values())
                for n in c.GRIDS for off in (0,len(first)))]
    later = [i for i in range(len(second)) if any(any(prev['short',n][i].values()) for n in c.GRIDS)]
    c.require(len(selected)==133 and len(later)==445, 'Changed selection')
    sample_a = [i for i,t in enumerate(first) if t%3==0 and i not in selected]
    single = [poses[2*len(first)+i] for i,t in enumerate(other) if t%3==0]
    sample_b = [frames[i] for i,t in enumerate(second) if t%3==0 and i not in later]
    groups = []
    for j,off in enumerate((0,len(first))):
        extra = [poses[i+off] for i in sample_a] + single + sample_b
        groups.append(dict(first=[poses[i+off] for i in selected],
                           second=[frames[i] for i in later],extra=extra))
    counts = dict(firstPaired=len(selected)+len(sample_a), firstSingle=len(single),
                  secondSingle=len(later)+len(sample_b), reference=17)
    return groups, counts


def report():
    pin = sources()
    groups, counts = inputs()
    controls = c.read(height.OUTPUT)['channels']

    def run(row):
        n, j = row['grid'], row['waistIndex']
        payload = dict(n=n, control=row['forbidden'], **groups[j])
        raw = subprocess.check_output(['node',JS],cwd=c.ROOT,text=True,timeout=300,
                                      input=json.dumps(payload,allow_nan=False))
        details = json.loads(raw)
        c.require(details['control']==row['forbidden'] and len(details['checks'])==2,
                  'Changed centreline or battery test')
        return dict(grid=n, waistIndex=j, **details)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(run,controls,timeout=420))
    c.require(len(results)==4 and sources()==pin, 'Changed inputs or checks')
    excluded = all(v['survivor'] is None and v['unresolved']==0
                   for r in results for v in r['checks'])
    gap_excluded = all(v['survivor'] is None or v['withGap']['survivor'] is None
                       for r in results for v in r['checks'])
    return dict(sources=pin, gapExcluded=gap_excluded, shape='short', counts=counts, channels=results,
                excluded=excluded, pairAloneExcluded=all(r['upper']<150 for r in results),
                differentEnvelope=None, loadedMotion=None, humanFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result['counts'],result['excluded'],result['pairAloneExcluded'])

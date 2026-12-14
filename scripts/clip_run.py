"""Select from standing only and replay on the original sample clock. Aggregate before export."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from scripts import path_fallback as fallback, rig_replay

ROOT, JS = fallback.ROOT, Path(__file__).with_name('path_clips.js')
source = fallback.axis.source.source
GROUPS = {'longer':8,'shorter':0}


def hashes():
    files = ('scripts/path_clips.js','scripts/clip_run.py','project/path-fallback.json')
    return {**fallback.hashes(),**rig_replay.sources(),
            **{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def inputs():
    records = source.survey()
    profiles = [{k:r[k] for k in source.rig.MM} for r in records]
    result = source.control.batches(profiles,'select',size=200,script=JS)
    old = json.loads((ROOT/'project/path-fallback.json').read_bytes())['half20Axis']['ends']
    groups = {key:[(p,v) for p,v in zip(profiles,result,strict=True) if v and v['extra']==i]
              for key,i in GROUPS.items()}
    if any(len(v)!=old[k] for k,v in groups.items()) or sum(map(bool,result))!=old['switched']:
        raise ValueError('Changed standing choices')
    return groups


def compute():
    before = hashes()
    counts,frames = rig_replay.sample()
    groups = inputs()
    if len(frames)!=662 or sum(r['omitted'] for r in counts.values())!=60:
        raise ValueError('Changed schedule')

    def job(batch):
        out = source.control.call(dict(method='replay',tasks=[p for p,_ in batch],frames=frames),JS)
        if any(not r or r['choice']!=v for r,(_,v) in zip(out,batch,strict=True)):
            raise ValueError('Setting changed during motion')
        return out

    output = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for label,items in groups.items():
            groups_out = pool.map(job,[items[i:i+12] for i in range(0,len(items),12)])
            output[label] = [row for batch in groups_out for row in batch]
            if hashes()!=before:
                raise ValueError('Changed sources')
    return before,counts,output

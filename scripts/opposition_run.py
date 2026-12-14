"""Rebuild the recorded control first, then replay that exception and the library on paired dimensions."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from scripts import share_exception as prior

ROOT, JS = prior.run.ROOT, Path(__file__).with_name('panel_opposition.js')
source = prior.run.grid.source
MODES, GRIDS = prior.MODES, prior.GRIDS
RULES = ('fixed','partial','opposite','capped','unanimous')


def hashes():
    files = ('scripts/panel_opposition.js','scripts/opposition_run.py','desk/panel-opposition.js',
             'project/share-exception.json')
    return {**prior.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def compute():
    before = hashes()
    _,_,frames = prior.run.grid.share_run.torso.samples()
    ids = [p['id'] for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
    clips = source.control.batches(ids,'recorded',frames,size=1,script=JS)
    old = json.loads((ROOT/'project/share-grid.json').read_bytes())['recorded']['drawings']
    failed = [j for group in clips for j,r in enumerate(group) if prior.loss(r['shoulders'],'partial')]
    if len(failed)!=old['partial']['eitherWorse'] or len(ids)!=13 or any(len(r)!=662 for r in clips):
        raise ValueError('Changed replay')
    j, = set(failed)
    tasks = [{k:r[k] for k in source.rig.MM} for r in source.survey()]

    def job(i):
        data = tasks[i:i+80]
        rows = source.control.call(dict(tasks=data,frames=[frames[j]],method='survey'),JS)
        if len(data)!=len(rows) or any(len(r['survey'])!=16 for r in rows):
            raise ValueError('Missing records')
        return rows

    with ThreadPoolExecutor(max_workers=8) as pool:
        survey = [v for batch in pool.map(job,range(0,len(tasks),80)) for v in batch]
    if before!=hashes() or len(survey)!=5428:
        raise ValueError('Changed sources')
    return before,[f[0] for f in frames],clips,survey

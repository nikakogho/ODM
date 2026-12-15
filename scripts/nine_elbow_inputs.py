"""Reduce the two recordings to blocked poses after reproducing the matched controls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import nine_branch as prior

b,require = prior.b,prior.require
JS = 'scripts/nine_elbow_inputs.js'


def sources():
    pin = prior.sources()
    require(pin==b.read(prior.OUTPUT)['sources'],'Changed branch inputs')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (prior.OUTPUT,JS,'scripts/nine_elbow_inputs.py')}}


def verify(payload):
    ref, = [r for r in b.read(prior.OUTPUT)['rows']
            if (r['shape'],r['kg'])==(payload['shape'],payload['kg'])]
    for old,new in zip(ref['groups'],payload['selected'],strict=True):
        require(old['label']==new['label'],'Wrong group')
        for j in (0,-1):
            expected = old['common'][j]
            require(expected['eligible']==new['eligible'],'Changed eligible positions')
            for k in ('any','low','high','fixed','projected','line','back'):
                require(expected[k]==sum(x['hits'][j][k] for x in new['blocked']),'Changed hits')


def reduce_cases(folder):
    pin = sources()
    folder.mkdir()
    eyes,ends,groups,radius = prior.inputs()
    def prepare(case):
        shape,base = case[:2]
        trials = [prior.trial(case,eyes,ends,x)[1] for x in prior.BRANCHES]
        payload = dict(shape=shape,mesh=64,radius=radius,trials=trials,groups=groups)
        raw = subprocess.check_output(['node',JS],cwd=b.ROOT,timeout=420,text=True,
                                      input=json.dumps(payload,allow_nan=False))
        result = dict(json.loads(raw),kg=base.kg)
        verify(result)
        path = folder/f'{shape}-{base.kg}.json'
        with path.open('x',encoding='utf8') as stream:
            json.dump(result,stream,allow_nan=False)
        print(shape,base.kg,[len(g['blocked']) for g in result['selected']],flush=True)
        return path.name,sha256(path.read_bytes()).hexdigest()
    with ThreadPoolExecutor(max_workers=4) as pool:
        files = dict(pool.map(prepare,prior.d.prepare()))
    require(pin==sources() and len(files)==9,'Incomplete controls')
    (folder/'identity.json').write_text(json.dumps(dict(sources=pin,files=files)),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    reduce_cases(parser.parse_args().folder)

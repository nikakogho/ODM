"""Fresh revised-layout returns for tall bodies with valid static references."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_tall as static

ROOT, read, require = static.ROOT, static.read, static.require
base, study = static.model.motion, static.model.study
STEPS, filename = base.STEPS, base.filename


def sources():
    pin = static.sources()
    require(pin==read(static.OUTPUT)['sources'],'Changed static inputs')
    return {**pin, **{k:sha256((ROOT/k).read_bytes()).hexdigest()
                      for k in (static.OUTPUT,'scripts/nine_tall_cases.py')}}


def run(job):
    folder,kg,dt,ref = job
    setup = static.prepare(kg)
    require(setup[1].kg==kg and setup[-1]==ref['matchM'],'Changed body or full support')
    target = base.experiment.targets(setup)[base.K]
    require(target['referenceM']==ref['referenceM'],'Changed static gate')
    experiment = study.experiment
    def transfer(label,method,model):
        # Replace the literal short job key at the entry to the simulation.
        require(label==(60,'short',dt,1.9) and model is setup,'Different replay adapter')
        return experiment((kg,static.SHAPE,dt,1.9),method,model)
    with patch.object(study,'experiment',transfer),patch.object(base,'PLANE',static.PLANE):
        base.run((folder,'revised',dt,setup,target))
    data = read(filename(folder,'revised',dt))
    for record in (data['ascent'],data['result']['trip']):
        if record:
            require((record['kg'],record['profile'])==(kg,static.SHAPE),'Wrong loaded body')


def generate(folder):
    pin = sources()
    rows = [r for r in read(static.OUTPUT)['rows'] if r['case']=='revised' and not r['stop']]
    folder.mkdir()
    for r in rows:
        (folder/str(r['kg'])).mkdir()
    jobs = [(folder/str(r['kg']),r['kg'],dt,r) for dt in sorted(STEPS) for r in rows]
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,jobs,timeout=1200))
    require(pin==sources(),'Changed motion inputs')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    generate(parser.parse_args().folder)

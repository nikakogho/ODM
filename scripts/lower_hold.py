"""Check the fixed-frame hold when more of the same 30 kg moves with the lower segment."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import line_inventory as line

run,READ,require = line.run,line.READ,line.require
entry,base = run.entry,run.fixed.reference
OUTPUT = 'project/lower-hold.json'
ORDER = (60,120,90)


def sources():
    data = READ(line.OUTPUT)
    require(data['sources']==line.sources(),'Changed line inventory')
    return {**data['sources'],line.OUTPUT:sha256((run.ROOT/line.OUTPUT).read_bytes()).hexdigest(),
            'scripts/lower_hold.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def previous(kg,dt):
    row, = [r for r in READ(run.fixed.OUTPUT)['rows'] if (r['variant'],r['mode'],r['kg'],r['dt'])
            ==('both','reference',kg,dt)]
    return row


def config(folder,kg,dt):
    cfg,_,_ = entry.setup(folder,'reference',kg)
    mid = entry.mid.config(folder,'reference')
    for side in ('left','right'):
        key = side+'_eye_lower_local_m'
        cfg['geometry'][key] = mid['geometry'][key]
    require(run.prior.DIGEST(cfg)==previous(kg,dt)['inputHash'],'Changed reference geometry')
    lower = READ(line.OUTPUT)['inventory']['allBelowKg']
    require(cfg['equipment']==dict(mass_kg=30.,lower_fraction=.2) and lower==7.01,'Unexpected mass split')
    cfg['equipment']['lower_fraction'] = lower/30
    return cfg


def prepare(job):
    kg,dt = job
    with run.replay.inputs() as folders:
        folder = folders['reference']
        cfg = config(folder,kg,dt)
        tips = tuple(map(tuple,READ(entry.mid.source.OUTPUT)['meanTips']))
        captured = []
        original = run.inputs.prepare
        def capture(*args):
            result = original(*args)
            captured.append(result)
            return result
        with patch.object(entry,'setup',return_value=(cfg,tips,0.)),patch.object(run.inputs,'prepare',capture):
            row = base.batch((folder,'lower',kg,dt))
    start, = captured
    dyn,state,_,_ = start
    body = dyn.i22b.i21.a5b.body
    require(abs(body.lower_mass_kg-(kg*cfg['person']['lower_fraction']+7.01))<1e-9
            and abs(body.upper_mass_kg+body.lower_mass_kg-kg-30)<1e-9,'Incorrect segment masses')
    require(row['inputHash']==run.prior.DIGEST(cfg) and row['endHash']==run.prior.DIGEST(state.body_state_26)
            and row['adjustedHash']==run.prior.DIGEST(base.translate(cfg,row['shiftMm'])),'Changed preparation')
    return start,dict(row,lowerMassKg=body.lower_mass_kg,upperMassKg=body.upper_mass_kg)


def hold(job):
    return prepare(job)[1]


def report():
    identity = sources()
    rows = []
    with ProcessPoolExecutor(max_workers=3) as pool:
        for kg in ORDER:
            batch = list(pool.map(hold,[(kg,dt) for dt in entry.PLAN['dt']],timeout=600))
            rows.extend(batch)
            if not all(r['continuous'] for r in batch):
                break
    require(sources()==identity,'Changed sources')
    return dict(sources=identity,rows=rows,passed=len(rows)==9 and all(r['continuous'] for r in rows))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')

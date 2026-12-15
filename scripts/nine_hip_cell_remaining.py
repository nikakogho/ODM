"""Check the preselected bow against its baseline on the other 24 recorded poses."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_hip_cell_cases as pilot

ROOT,require = pilot.ROOT,pilot.require
POSES = tuple(v for v in range(27) if v not in pilot.POSES)
SHIFTS = (0,.5)
WORKER = pilot.WORKER.replace('[m.standing(),...turns]', 'turns')


def sources():
    name = 'scripts/nine_hip_cell_remaining.py'
    return {**pilot.sources(),name:sha256((ROOT/name).read_bytes()).hexdigest()}


def replay():
    turns = [r['pose'] for r in pilot.ref.prior.step.dip.prior.band.prior.turn_check.hand.inputs()
             if r.get('scheduled') and r['group']=='left-turn']
    step, = [q for q in pilot.read('project/rig-poses.json')['poses'] if q['id']=='right-step']
    require(len(turns)==25 and len(POSES)==24 and WORKER!=pilot.WORKER,'Incorrect holdout')
    records = pilot.ref.prior.sample()
    args = dict(turns=[step if i==1 else turns[i-2] for i in POSES],
                layout=pilot.ref.d.rows.geometry('LBD',10),shifts=SHIFTS)
    def worker(rows):
        data = dict(args,tasks=[r['profile'] for r in rows])
        result = subprocess.check_output(['node','-e',WORKER],input=json.dumps(data,allow_nan=False),
                                         cwd=ROOT,timeout=150,text=True)
        return json.loads(result)
    with ThreadPoolExecutor(max_workers=3) as pool:
        return [v for batch in pool.map(worker,[records[i:i+6] for i in range(0,128,6)])
                for v in batch]


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    pin = sources()
    rows = replay()
    require(len(rows)==128 and pin==sources(),'Changed inputs')
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open('x',encoding='utf8') as fp:
        json.dump(dict(sources=pin,rows=rows),fp,allow_nan=False)

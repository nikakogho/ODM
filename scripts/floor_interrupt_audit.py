"""Locate the first energy discrepancy without changing a model step or threshold."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import floor_interrupt_cases as cases

LIMIT = .003


def audit(job):
    original,folder,event,pin = job
    step = cases.study.floor.advance
    dt = cases.PLAN['step']
    start = round(event/dt)
    tick = -1
    prior = None
    origin = work = losses = floor = offset = 0.
    points = []

    def observe(ctx,m,q,v,paid,speed,delta,mu):
        nonlocal tick,prior,origin,work,losses,floor,offset
        out,r = step(ctx,m,q,v,paid,speed,delta,mu)
        tick += 1
        if not tick:
            origin = r['energy']
        else:
            old,line,rate = prior
            # Actual angular travel versus the initial speed over the same step.
            travel = line-paid
            offset += 2*old['pull']*(travel+rate*dt)
            work += 2*old['pull']*travel+dt*(old['power']+2*old['pull']*rate)
            losses += dt*old['loss']
            floor += old['work']
        points.append([float(r['energy']-origin-work+losses-floor),float(offset)])
        prior = r,paid,speed
        return out,r

    with patch.object(cases.study.floor,'advance',observe):
        cases.run(job[1:])
    def read(where):
        with np.load(where/(str(event)+'.npz'),allow_pickle=False) as blob:
            return json.loads(str(blob['record'])),blob['trace']
    before,trace = read(original)
    same,again = read(folder)
    cases.require(before==same and np.array_equal(trace,again),'Diagnostic changed replay')
    values = np.asarray(points)
    peak = int(np.argmax(abs(values[:,0])))
    first = np.flatnonzero(abs(values[:,0])>=LIMIT)
    first_contact = np.flatnonzero(trace[:,cases.COLUMNS.index('floorN')]>1e-7)
    cases.require(len(values)==start+len(trace) and
                  abs(abs(values[peak,0])-before['result']['stats']['maxResidualJ'])<1e-7,
                  'Unmatched energy record')
    def moment(i):
        return dict(afterS=float((i-start)*dt),errorJ=values[i,0],offsetJ=values[i,1])
    contact = start+int(first_contact[0]) if len(first_contact) else None
    return dict(eventS=event,traceHash=before['traceHash'],maxBeforeJ=float(max(abs(values[:start+1,0]))),
                atEvent=moment(start),firstExcess=moment(first[0]) if len(first) else None,
                peak=moment(peak),atContact=moment(contact) if contact is not None else None,
                end=moment(len(points)-1))


def generate(original,folder):
    pin = cases.sources()
    folder.mkdir()
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(audit,[(original,folder,e,pin) for e in cases.PLAN['events']],timeout=660))
    cases.require(pin==cases.sources(),'Changed case sources')
    with (folder/'audit.json').open('x',encoding='utf8') as stream:
        json.dump(rows,stream,allow_nan=False,indent=2)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('original','folder'):
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)

"""Compare drive tracking against a length-prescribed virtual transfer."""
import argparse
from hashlib import sha256
import json
from math import exp,pi
from pathlib import Path

from scripts import floor_drive as drive

timed,prior = drive.timed,drive.prior
read,ROOT,require = timed.read,timed.ROOT,timed.require
OUTPUT = 'project/drive-transfer.json'


def sources():
    identity = timed.sources()
    require(identity==read(timed.OUTPUT)['sources'],'Changed timed transfer')
    return {**identity,**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            (timed.OUTPUT,'scripts/floor_drive.py','scripts/drive_transfer.py')}}


def report():
    identity = sources()
    kg = 90
    profile = 'middle'
    original = timed.path.prior.hold.reference()[:3]
    shape = timed.path.pitch.floor.shapes()[profile]
    m = timed.path.pitch.Model(**next(r['model'] for r in read(timed.path.OUTPUT)['cases']
                                     if r['kg']==kg and r['profile']==profile))
    with timed.h.run.replay.inputs() as dirs:
        cfg = timed.h.config(dirs['reference'],kg,.001)
    lengths = next(r['fine'] for r in read(prior.equal.line.OUTPUT)['cases']
                   if r['kg']==kg and r['profile']==profile and r['mu']==.3)
    base = next(c for c in read(timed.OUTPUT)['cases'] if c['kg']==kg)
    d = cfg['drive']
    minimum = d['tail_tension_n']/exp(d['capstan_mu']*2*pi*d['capstan_wraps'])
    original_pull = base['runs'][1]['trace'][0]['pullN']
    require(original_pull<minimum,'Recheck unloaded starting condition')
    runs = []
    for trim in (False,True):
        for dt in timed.STEPS:
            ctx = timed.floor.kernel.experiment(original,cfg,kg,shape)
            runs.append(drive.replay(ctx,m,cfg,lengths['endMm']/1000,dt,trim))
    require(identity==sources(),'Changed inputs')
    return dict(sources=identity,kg=kg,profile=profile,gearKg=30,mu=.3,unloadedN=original_pull,
                minimumN=minimum,originalStartMm=lengths['startMm'],matchMm=lengths['endMm'],runs=runs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')

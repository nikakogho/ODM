"""Audit the 32 Nm intervention against two recorded controls at identical resolution."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import lower_stop_cases as run

cap,ROOT,read,require = run.cap,run.ROOT,run.read,run.require
OUTPUT = 'project/lower-stop.json'
NAME = '120-0-250'


def sources():
    return {**run.sources(),'scripts/lower_stop.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def summarize(folder,row,limit,work,trace_hash):
    post = read(folder/(NAME+'.loss'))['post']
    require(cap.loss.low.DIGEST(post)==row['postHash'],'Changed body motion')
    t,y,vy,request,spin,speed = np.asarray(post).T
    dt = run.STEP
    trigger = row['triggerS']
    require(len(t)==round(3/dt)+1 and t[0]==trigger and t[-1]==row['endS'],'Incomplete event')
    suffix = '.energy.npz' if limit is None else '.cap.npz'
    with np.load(folder/(NAME+suffix),allow_pickle=False) as data:
        trace = data['trace']
        require(sha256(trace.tobytes()).hexdigest()==trace_hash and
                tuple(data['columns'])==cap.energy.cases.COLUMNS,'Changed energy history')
    event = round(trigger/dt)
    signals = dict(zip(cap.energy.cases.COLUMNS,trace.T,strict=True))
    require(np.array_equal(signals['time'][event:],t[:-1]),'Missing step')
    tension = np.maximum(signals['left_tension'],signals['right_tension'])
    require(abs(max(tension)-row['peakTensionN'])<1e-8,'Recheck tension convention')
    # Use speed and spin alone. Requested brake fraction is not the applied torque.
    outside = np.flatnonzero((speed>.015)|(spin>.030))
    quiet = None if outside[-1]==len(t)-1 else float(t[outside[-1]+1]-trigger)
    first = cap.first_low(folder/(NAME+'.loss'),row)
    stride = round(.025/dt)
    return dict(limitNm=limit,passed=row['passed'],dropMm=row['dropMm'],firstLow=first,
                finalDropMm=row['finalDropMm'],peakAfterN=float(max(tension[event:])),
                quietFromS=quiet,brakeJ=work,prefixHash=row['prefixHash'],traceHash=trace_hash,
                interfaceJ=row['energy']['maximum_interface_mismatch_j'],
                dropSeriesMm=np.round((y[0]-y[::stride])*1000,5).tolist())


def report(folder,archive,control):
    pin = sources()
    require(read(folder/'experiment.json')==dict(limitNm=run.LIMIT,dt=run.STEP,sources=run.sources()),
            'Changed case metadata')
    hashes,_,_ = cap.energy.cases.runs.inputs()
    earlier = read(cap.OUTPUT)
    held,_ = cap.measure(control,archive,run.STEP,hashes)
    require([held]==earlier['rows'],'Changed 40 Nm control')
    with patch.object(run.replay,'LIMIT',run.LIMIT):
        lower,outcome = cap.measure(folder,archive,run.STEP,hashes)
    require(outcome is not None,'Incomplete intervention')
    baseline, = [r for r in read(cap.loss.OUTPUT)['rows'] if r['dt']==run.STEP and r['kg']==120]
    for key in ('kg','dt','triggerS','startMm','startDownSpeed','prefixHash','endS'):
        require(baseline[key]==held[key]==lower[key],'Unmatched '+key)
    require(held['originalHash']==lower['originalHash'] and
            lower['unchangedSteps']<held['unchangedSteps'],'Unexpected intervention order')
    rows = [summarize(archive/'loss',baseline,None,held['oldBrakeJ'],held['originalHash']),
            summarize(control,held,earlier['limitNm'],held['brakeJ'],held['traceHash']),
            summarize(folder,lower,run.LIMIT,lower['brakeJ'],lower['traceHash'])]
    require(pin==sources(),'Changed source files')
    return dict(sources=pin,wearerKg=120,equipmentKg=30,dt=run.STEP,displayStepS=.025,
                rows=rows,intervention={k:v for k,v in lower.items() if k!='plot'},
                previousTimeout=earlier['incomplete'],gridAgreement=None,hardwareVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('folder','archive','control','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder,args.archive,args.control)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')

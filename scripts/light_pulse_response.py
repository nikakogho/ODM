"""Check the shared-command response after reducing the lower gear allowance."""
import argparse
from hashlib import sha256
from itertools import product
import json
from math import dist
from pathlib import Path

from scripts import light_pulse_cases as cases

base,ROOT,READ = cases.base,cases.ROOT,cases.READ
require = base.require
OUTPUT = 'project/light-pulse-response.json'


def sources():
    path = 'scripts/light_pulse_response.py'
    return {**cases.sources(),path:sha256((ROOT/path).read_bytes()).hexdigest()}


def verify(cfg,kg,previous,start):
    require(cfg['equipment']==dict(mass_kg=30,lower_fraction=.2),'Wrong equipment')
    original = dict(cfg,equipment=dict(mass_kg=40,lower_fraction=.4))
    require(base.low.DIGEST(original)==previous['inputHash'],'Other changes to reference')
    d = start['derived']
    require(d['input_sha256']==base.low.DIGEST(cfg) and not d['old_motion_reused']
            and d['total_mass_kg']==kg+30 and d['lower_mass_kg']==round(.55*kg)+6
            and d['upper_mass_kg']==round(.45*kg)+24,'Different mass allocation')


def compare_starts(start,prior):
    def shift(key):
        return 1000*max(dist(a,b) for a,b in zip(start[key],prior[key],strict=True))
    return dict(kg=start['kg'],maxEyeShiftMm=shift('eyeM'),maxTipShiftMm=shift('tips'),
                beforeN=prior['loads'],afterN=start['loads'])


def brake_windows(raw,expected):
    """Compare three complete seconds after the first recorded full brake."""
    require(base.low.DIGEST(raw['frames'])==expected['framesHash'],'Unmatched frames')
    frames = [f for f in raw['frames'] if f['phase']=='BRAKE_HOLD' and f['brake_fraction']==1]
    require(len(frames)>=151,'Short hold record')
    start = frames[0]['elapsed_s']
    require(all(abs(f['elapsed_s']-start-i*.02)<1e-9 for i,f in enumerate(frames[:151])),
            'Incomplete brake window')
    peaks = []
    for n in range(3):
        speeds = [abs(f['body_state_26'][i]) for f in frames[50*n+1:50*n+51] for i in (11,24)]
        peaks.append(max(speeds))
    return dict(firstFullS=start,peakVerticalRadPerS=peaks)


def report(folder,previous_folder):
    identity = sources()
    stamp = READ(folder/'starts.json')
    hashes,grid,_ = cases.r.runs.inputs()
    require(stamp['inputs']==hashes and stamp['plan']==cases.PLAN
            and stamp['sources']==cases.sources(),'Preflight mismatch')
    eligible = cases.eligible(stamp['starts'])
    starts = {(s['kg'],s['dt']):s for s in stamp['starts']}
    prior = READ(base.OUTPUT)
    earlier = {(s['kg'],s['dt']):s for s in prior['starts']}
    old = {(v['kg'],v['sign'],v['dt']):v for v in prior['rows'] if v['mode']=='shared'}
    fine = min(base.STEPS)
    shifts = [compare_starts(starts[k,fine],earlier[k,fine]) for k in eligible]
    quiet,rows,groups,pairs = {},[],{},[]
    for task in sorted(grid,key=lambda j:abs(j[1][1][1])):
        kg,sign,dt = task[1][1][:3]
        if kg not in eligible:
            continue
        data,trace = base.low.pulse.load(folder,'shared',task,hashes,stamp['sources'])
        raw = data['raw']
        previous = old[kg,sign,dt]
        verify(raw['inputs'],kg,previous,starts[kg,dt])
        if not sign:
            quiet[kg,dt] = dict(prefix=cases.r.runs.a.b.prefix(raw))
        row,obs,_ = base.low.analyze(data,trace,dict(mode='shared',kg=kg,sign=sign,dt=dt),
                                     quiet[kg,dt],starts[kg,dt],None)
        require(row['appliedImpulseNms']==previous['appliedImpulseNms'],'Changed exposure')
        if row['executed']:
            row['settling'] = base.settling(raw)
        if sign and kg==60 and row['executed']:
            before = READ(previous_folder/'shared'/cases.r.runs.name(task))['raw']
            row['brakeComparison'] = dict(old=brake_windows(before,previous),new=brake_windows(raw,row))
        groups.setdefault((kg,sign),{})[dt] = (row,trace,obs)
        rows.append(row)
    require(set(groups)==set(product(eligible,cases.PLAN['signs'])) and len(rows)==2*len(groups),
            'Missing conditions')
    for (kg,sign),values in groups.items():
        (x,a,oa),(y,b,ob) = [values[dt] for dt in base.STEPS]
        joint = base.compare(a,b,min(x['throughS'],y['throughS']))
        full = base.low.nominal.baseline.pair(oa,ob)
        pairs.append(dict(kg=kg,sign=sign,common=joint,full=full,
                          passed=x['passed'] and y['passed'] and full['agreement']))
    require(sources()==identity and hashes==cases.r.runs.inputs()[0],'Changed inputs')
    return dict(sources=identity,plan=cases.PLAN,starts=stamp['starts'],shifts=shifts,
                eligible=eligible,rows=rows,pairs=pairs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['folder','previous','output']:
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder,args.previous)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')

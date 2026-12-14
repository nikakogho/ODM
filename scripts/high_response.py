"""Compare higher virtual force points against the earlier 100 mm disturbance grid."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts import high_cases as trial, raised_response as low, endpoint_effects as effects
from scripts.roll_timing import compare, require

ROOT,READ = trial.ROOT,trial.start.READ
OUTPUT = 'project/high-response.json'
STEPS = (.0005,.00025)


SCENARIO = 'simulation/scenarios/integration_i2_supported_ascent_3d.json'


def settling(raw):
    """Bound uninterrupted intervals using observed violations, without interpolating passes."""
    limits = READ(SCENARIO)
    phase = raw['frames'][-1]['phase']
    frames = [f for f in raw['frames'] if f['phase']==phase]
    require(phase in ('BRAKE_HOLD','TARGET_SETTLE') and frames==raw['frames'][-len(frames):],
            'Unexpected last phase')
    if frames[-1]['elapsed_s']==frames[-2]['elapsed_s']:
        require(all(frames[-1][k]==frames[-2][k] for k in ['body_state_26','com_velocity_m_per_s']),
                'Conflicting terminal observations')
        frames = frames[:-1]
    t = np.array([f['elapsed_s'] for f in frames])
    require(np.all(np.diff(t)>0) and np.max(np.diff(t))<.020001,'Frame gap')
    state = np.array([f['body_state_26'] for f in frames])
    v = np.array([f['com_velocity_m_per_s'] for f in frames])
    spin = np.maximum(np.linalg.norm(state[:,10:13],axis=1),np.linalg.norm(state[:,23:26],axis=1))
    yaw = np.max(abs(state[:,[11,24]]),axis=1)
    motion = np.linalg.norm(v,axis=1)
    gates = limits['development_gates']
    def witness(series,limit):
        over = t[series>limit]
        # Allow a frame before the first recorded phase and one controller period at the end.
        worst = np.diff(np.r_[t[0]-.02,over,t[-1]+.005]).max()
        return dict(maxGapS=round(float(worst),6),failures=len(over),
                    lastSecondPeak=float(series[t>t[-1]-1].max()),last=float(series[-1]))
    speed = gates['maximum_final_com_speed_m_per_s']
    angular = gates['maximum_final_body_angular_speed_rad_per_s']
    return dict(phase=phase,firstSeenS=float(t[0]),speed=witness(motion,speed),
                lateral=witness(abs(v[:,0]),speed),spin=witness(spin,angular),yaw=witness(yaw,angular))


def sources():
    return {**trial.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in [SCENARIO,low.OUTPUT,'scripts/high_response.py','scripts/raised_response.py',
                      'scripts/endpoint_effects.py','scripts/roll_timing.py',
                      'scripts/contact_passive.py','scripts/roll_cases.py',
                      'simulation/src/odm_sim/stage08a_multibody_3d.py']}}


def response(data,trace,row,old):
    """The raw hashes are recorded before correcting the display centres on this local copy."""
    sign,kg = row['sign'],row['kg']
    raw = data['raw']
    ref = trial.reference(kg)
    centres = np.array([raw['frames'][0]['lines'][s]['anchor_m'] for s in trial.prior.SIDES])
    ends = np.array(ref['ends'])
    np.testing.assert_allclose(np.linalg.norm(ends-centres,axis=1),.1,atol=1e-9,rtol=0)
    effects.correct(raw,ends,centres)
    post = low.coast(raw,sign,row['endS'])
    after = [f for f in raw['frames'] if 2.5<=f['elapsed_s']<row['endS']]
    reverse = next((f['elapsed_s'] for f in after if sign*low.momentum_z(f,raw['inputs'])<=0),None)
    clock = trace['time_s']
    at = (trace['controller']==1)&(clock>=2.5)
    t,angle = clock[at],trace['tilt_rad'][at]
    before = t<=old['tripS']+1e-10
    stop = float(t[before][-1])
    require(abs(stop-min(row['throughS'],old['tripS']))<1e-9,'Different tilt sampling clock')
    return dict(previousTripS=old['tripS'],previousReleaseRad=old['releaseRad'],
                throughS=stop,tiltRad=float(angle[before][-1]),reverseS=reverse,
                coast=post,minimumAfterRad=float(angle.min()),minimumAfterS=float(t[angle.argmin()]))


def report(folder):
    identity = sources()
    initial = low.read(folder/'starts.json')
    hashes,grid,_ = trial.r.runs.inputs()
    case_sources = trial.sources()
    require(initial['inputs']==hashes and initial['sources']==case_sources and
            initial['plan']==trial.PLAN,'Preflight mismatch')
    starts = {(s['kg'],s['dt']):s for s in initial['starts']}
    require(len(initial['starts'])==len(starts)==4,'Incomplete preflight')
    for (kg,dt),s in starts.items():
        base = trial.reference(kg)
        require(all(s[k]==base[k] for k in ['inputHash','initialHash','startHash','startFault','ready'])
                and s['ready'] and s['startFault']=='NONE','Changed reference')
    old = {(v['mode'],v['kg'],v['sign'],v['dt']):v for v in READ(low.OUTPUT)['rows']}
    plots,rows,pairs,groups = [],[],[],{}
    for mode in trial.PLAN['modes']:
        quiet = {}
        for task in sorted(grid,key=lambda j:abs(j[1][1][1])):
            kg,sign,dt = task[1][1][:3]
            data,trace = low.pulse.load(folder,mode,task,hashes,case_sources)
            if not sign:
                quiet[kg,dt] = dict(prefix=trial.r.runs.a.b.prefix(data['raw']))
            row,obs,series = low.analyze(data,trace,dict(mode=mode,kg=kg,sign=sign,dt=dt),
                                         quiet[kg,dt],starts[kg,dt],None)
            if row['executed']:
                row['settling'] = settling(data['raw'])
            prior = old[mode,kg,sign,dt]
            require(row['appliedImpulseNms']==prior['appliedImpulseNms'],'Changed exposure')
            if sign:
                row['response'] = response(data,trace,row,prior)
            if sign==1 and dt==.00025:
                # Keep the true controller peak even when it precedes release.
                ctrl = np.flatnonzero(trace['controller'])
                peak = ctrl[np.argmax(trace['tilt_rad'][ctrl])]
                values = dict(series)
                values[round(float(trace['time_s'][peak]),6)] = round(row['peakRad'],8)
                plots.append(dict(mode=mode,kg=kg,values=sorted(values.items())))
            groups.setdefault((mode,kg,sign),{})[dt] = (row,trace,obs)
            rows.append(row)
    require(set(groups)==set(product(trial.PLAN['modes'],(60,120),(-1,0,1)))
            and len(rows)==24 and len(plots)==4,'Incomplete grid')
    for (mode,kg,sign),values in groups.items():
        (x,a,oa),(y,b,ob) = [values[dt] for dt in STEPS]
        joint = compare(a,b,min(x['throughS'],y['throughS']))
        full = low.nominal.baseline.pair(oa,ob)
        pairs.append(dict(mode=mode,kg=kg,sign=sign,common=joint,full=full,
                          passed=x['passed'] and y['passed'] and full['agreement']))
    require(sources()==identity and hashes==trial.r.runs.inputs()[0],'Changed sources')
    return dict(sources=identity,plan=trial.PLAN,starts=initial['starts'],rows=rows,pairs=pairs,plots=plots)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['folder','output']:
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')

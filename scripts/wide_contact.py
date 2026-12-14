"""Vertical angular momentum from recorded motion, line forces and wall reactions."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts import wide_contact_cases as wide

prior,READ,ROOT = wide.prior,wide.READ,wide.ROOT
base,require,V = prior.base,prior.require,wide.V
OUTPUT = 'project/wide-contact.json'


def sources():
    return {**wide.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
             for k in ['scripts/wide_contact.py','scripts/contact_rows.py',
                       'simulation/src/odm_sim/stage08a_multibody_3d.py']}}


def momentum(f,cfg):
    y,center = f['body_state_26'],f['com_m']
    lower = sum(cfg[k]['mass_kg']*cfg[k]['lower_fraction'] for k in ('person','equipment'))
    total = sum(cfg[k]['mass_kg'] for k in ('person','equipment'))
    result = 0.
    for name,mass,j in (('lower',lower,0),('upper',total-lower,13)):
        p,q = y[j:j+3],V.quat_normalize(y[j+3:j+7])
        v,omega = y[j+7:j+10],y[j+10:j+13]
        inertia = tuple(mass*k*k for k in cfg['body'][name+'_radius_gyration_m'])
        spin = V.mat_vec(V.diagonal_world(q,inertia),omega)
        result += mass*V.cross(V.sub(p,center),V.sub(v,f['com_velocity_m_per_s']))[1]+spin[1]
    return result


def measures(f,s,cfg,ends):
    center = f['com_m']
    lines = [f['lines'][side] for side in ('left','right')]
    eyes = np.array([r['eye_m'] for r in lines])
    direction = ends-eyes
    direction /= np.linalg.norm(direction,axis=1)[:,None]
    tensions = np.array([r['tension_n'] for r in lines])
    require(center==s['com_m'] and list(tensions)==[s['left_tension_n'],s['right_tension_n']]
            and s['ground_normal_n']==0,'Unsynchronized forces')
    weights = np.cross(eyes-center,direction)[:,1]
    actual = weights@tensions
    equal = weights.sum()*tensions.mean()
    wall = (s['wall_cop_m'][0]-center[0])*s['wall_normal_n']
    return [f['elapsed_s'],momentum(f,cfg),wall,equal,actual-equal,wall+actual]


def audit(raw,row):
    require(base.low.DIGEST(raw['samples'])==row['sensorsHash']
            and base.low.DIGEST(raw['frames'])==row['framesHash']
            and base.low.DIGEST(raw['inputs'])==row['inputHash'],'Source mismatch')
    samples = {s['elapsed_i2_2c_s']:s for s in raw['samples']}
    frames = {f['elapsed_s']:f for f in raw['frames'] if f['elapsed_s']>=1.5}
    ends = np.array(base.trial.reference(row['kg'])['ends'])
    centres = np.array([[f['lines'][side]['anchor_m'] for side in ('left','right')] for f in frames.values()])
    require(np.max(abs(np.linalg.norm(centres-ends,axis=2)-.1))<1e-9,'Incorrect line ends')
    a = np.array([measures(f,samples[t],raw['inputs'],ends) for t,f in frames.items()])
    t,h = a.T[:2]
    require(t[0]==1.5 and t[-1]==row['endS'] and np.all(np.diff(t)>0)
            and np.diff(t).max()<.020001,'Missing frames')
    impulses = np.vstack((np.zeros(4),np.cumsum((a[1:,2:]+a[:-1,2:])*.5*np.diff(t)[:,None],axis=0)))
    delta = h-h[0]
    error = np.max(abs(delta-impulses[:,-1]))
    def at(time):
        i, = np.flatnonzero(t==time)
        return dict(zip(('wall','mean','imbalance','total','observed'),map(float,[*impulses[i],delta[i]])))
    return dict(kg=row['kg'],gear=raw['inputs']['equipment']['mass_kg'],dt=row['dt'],sign=row['sign'],
                n=len(t),maxErrorNms=float(error),peakChangeNms=float(max(abs(delta))),
                midpoint=at(2.),release=at(2.5),after=at(3.))


def references(heavy,light):
    audits,old,controls = [],{},{}
    for folder,path in [(heavy,base.OUTPUT),(light,prior.OUTPUT)]:
        for row in READ(path)['rows']:
            if row['mode']!='shared':
                continue
            kg,sign,dt = key = row['kg'],row['sign'],row['dt']
            raw = READ(folder/'shared'/f'{kg}-{sign}-{round(dt*1e6)}.json')['raw']
            audits.append(audit(raw,row))
            if path==prior.OUTPUT:
                old[key] = row
                if not sign:
                    controls[kg,dt] = raw
    require(len(audits)==24 and len(old)==12,'Incomplete previous grid')
    return audits,old,controls


def straight(a,b):
    def states(raw):
        return {f['elapsed_s']:f for f in raw['frames']}
    x,y = states(a),states(b)
    common = sorted(x.keys() & y.keys())
    return dict(matched=len(common),onlyOriginal=len(x)-len(common),onlySplit=len(y)-len(common),
                maxComM=max(float(np.linalg.norm(np.subtract(x[t]['com_m'],y[t]['com_m']))) for t in common),
                maxTensionN=max(abs(x[t]['lines'][k]['tension_n']-y[t]['lines'][k]['tension_n'])
                                for k in ('left','right') for t in common))


def report(folder,heavy,light):
    identity = sources()
    audits,old,controls = references(heavy,light)
    stamp = READ(folder/'starts.json')
    hashes,grid,_ = wide.cases.r.runs.inputs()
    require(stamp['plan']==wide.PLAN and stamp['sources']==wide.sources() and stamp['inputs']==hashes
            and wide.cases.eligible(stamp['starts'])==[60,120],'Different preflight')
    starts = {(x['kg'],x['dt']):x for x in stamp['starts']}
    rows,pairs,quiet,groups = [],[],{},{}
    for task in sorted(grid,key=lambda j:abs(j[1][1][1])):
        kg,sign,dt = task[1][1][:3]
        start,previous = starts[kg,dt],old[kg,sign,dt]
        require(all(start[k]==previous[k] for k in ['inputHash','initialHash','startHash']),'Changed start')
        data,trace = base.low.pulse.load(folder,'shared',task,hashes,stamp['sources'])
        path = folder/'shared'/wide.cases.r.runs.name(task)
        audit_data = READ(path.with_suffix('.audit'))
        probe = audit_data['probe']
        require(audit_data['raw']==sha256(path.read_bytes()).hexdigest()
                and audit_data['initial']==start['points'] and probe['calls']==data['calls'],
                'Incomplete point audit')
        raw = data['raw']
        if not sign:
            quiet[kg,dt] = dict(prefix=wide.cases.r.runs.a.b.prefix(raw))
        row,obs,_ = base.low.analyze(data,trace,dict(mode='shared',kg=kg,sign=sign,dt=dt),
                                    quiet[kg,dt],start,None)
        require(row['appliedImpulseNms']==previous['appliedImpulseNms'],'Changed exposure')
        row['points'] = probe
        row['continuous'] = probe['missingAny']==0
        if row['executed']:
            row['settling'] = base.settling(raw)
            row['yaw'] = audit(raw,row)
        if not sign:
            row['straight'] = straight(controls[kg,dt],raw)
        groups.setdefault((kg,sign),{})[dt] = (row,trace,obs)
        rows.append(row)
    require(set(groups)==set(product((60,120),(-1,0,1))) and len(rows)==12,'Incomplete grid')
    for (kg,sign),values in groups.items():
        (x,a,oa),(y,b,ob) = [values[dt] for dt in base.STEPS]
        joint = base.compare(a,b,min(x['throughS'],y['throughS']))
        full = base.low.nominal.baseline.pair(oa,ob)
        pairs.append(dict(kg=kg,sign=sign,common=joint,full=full,
                          passed=x['passed'] and y['passed'] and full['agreement'],
                          continuous=x['continuous'] and y['continuous']))
    require(sources()==identity and hashes==wide.cases.r.runs.inputs()[0],'Changed sources')
    return dict(sources=identity,plan=wide.PLAN,starts=stamp['starts'],previous=audits,rows=rows,pairs=pairs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['folder','heavy','light','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder,args.heavy,args.light)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')

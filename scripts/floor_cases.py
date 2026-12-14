"""Unoccupied return with a passive virtual floor. Retain the original fault stop."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

import numpy as np

from scripts import sole_return as sole

trip,READ,ROOT,require = sole.trip,sole.READ,sole.ROOT,sole.require
cases = trip.cases
world = cases.wide.model.SharedWorld
runs = cases.wide.cases.r.runs
V = cases.wide.V
PLAN = dict(profile='middle',kg=[60,120],steps=[.0005,.00025],equipmentKg=30,
            perFootNPerM=[0,10000,50000],poses=['stand','left-step'],
            floor='Initial standing sole plane, active only from the start of the return.',
            stop='Original comparison stop at first fault, energy failure or normal termination.')


def sources():
    require(READ(sole.OUTPUT)['sources']==sole.sources(),'Changed sole study')
    return {**sole.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in [sole.OUTPUT,'scripts/floor_cases.py','scripts/contact_assisted_screen.py']}}


def geometry(original,archive):
    mesh = json.loads(subprocess.check_output(['node',sole.JS],cwd=ROOT))[PLAN['profile']]
    geometry = {}
    for r in READ(trip.OUTPUT)['rows']:
        kg,dt = r['kg'],r['dt']
        _,up,_,base,_ = sole.motion(original,archive,r)
        raw = READ(archive/f'{kg}-0-{round(dt*1e6)}.json')['raw']
        hinge = np.array(raw['inputs']['body']['lower_com_to_joint_local_m'])
        ref,_ = sole.guide.a.base.trial.prior.reference(original,kg)
        R = sole.guide.fit.rotation(ref)
        ground = READ(sole.guide.SCENE)['ground_contact']['plane_y']['value']
        y = base['joint'][0]+sole.vertices(up[:1],mesh['dense']).min()
        previous, = [row for row in READ(sole.OUTPUT)['rows'] if (row['kg'],row['dt'])==(kg,dt)]
        p = previous['profiles'][PLAN['profile']]
        require(abs(y-p['joint']['startMm'])<1e-7,'Changed initial sole')
        for pose in PLAN['poses']:
            shift = np.zeros((2,3)) if pose=='stand' else np.asarray(mesh['offsets'][pose])
            points = (np.asarray(mesh['dense'])+shift[:,None,:])@R.T/1000+hinge
            geometry[kg,dt,pose] = (points,ground+y/1000,r['returnS'])
    return geometry


def reaction(points,plane,k,body):
    # One vertical, compression-only spring at the lowest vertex of each rigid foot.
    q = V.quat_normalize(body[3:7])
    up = V.rotate((q[0],-q[1],-q[2],-q[3]),(0.,1.,0.))
    # The energy ledger requires built-in floats throughout the dynamics.
    plane = float(plane)
    heights = points@up
    idx = heights.argmin(axis=1)
    gaps = [float(heights[j,i])+body[1]-plane for j,i in enumerate(idx)]
    depth = [max(0.,-g) for g in gaps]
    force = k*sum(depth)
    potential = .5*k*sum(x*x for x in depth)
    if not force:
        return min(gaps),0.,(0.,0.,0.),0.,0.
    dx = dz = power = 0.
    for j,i in enumerate(idx):
        x,y,z = V.rotate(q,tuple(points[j,i].tolist()))
        require(abs(y+body[1]-plane-gaps[j])<1e-10,'Sole projection mismatch')
        f = k*depth[j]
        dx += f*x
        dz += f*z
        power += f*(body[8]+body[12]*x-body[10]*z)
    return min(gaps),force,(dx/force,plane-body[1],dz/force),potential,power


class Floor:
    def __init__(self,geometry,k):
        self.points,self.plane,self.start = geometry
        self.k = k
        self.work = 0.
        self.rows = []
        self.samples = []
        self.error = 0.
        self.fault = None

    def boundary(self,contact):
        def apply(w,s,context,body,force,moment):
            result = contact(w,s,context,body,force,moment)
            if w.index*w.dt<self.start:
                return result
            gap,f,arm,energy,power = reaction(self.points,self.plane,self.k,body)
            self.samples.append((gap,f,energy,power))
            if not f:
                return result
            a,b,ground,wall,c,d = result
            load = (0.,f,0.)
            torque = V.cross(arm,load)
            point = V.add(body[:3],arm)
            kin = V._kinematics(s.i21.a5b.body,body)
            self.error = max(self.error,abs(V.dot(torque,kin['wl'])+f*kin['vl'][1]-power))
            change = replace(ground,force_n=load,normal_n=f,torque_about_lower_n_m=torque,
                             moment_about_com_n_m=V.cross(V.sub(point,kin['com']),load),
                             cop_world_m=point,penetration_m=-gap)
            return a,b,change,wall,c,d
        return apply

    def observe(self,step):
        def advance(w):
            tick = w.index
            t = tick*w.dt
            self.samples = []
            step(w)
            if t<self.start:
                return
            moved = w.index!=tick
            require(len(self.samples)==(5 if moved else 1),'Missing force evaluations')
            gap,f,energy,_ = self.samples[0]
            require(f==w.evaluation.ground.normal_n,'Unapplied ground force')
            if w.fault!='NONE' and self.fault is None:
                self.fault = t
            self.rows.append([t,gap,f,energy,self.work,max(x[1] for x in self.samples),w.rise])
            if moved:
                require(all(stage.ground.normal_n==sample[1] for stage,sample in
                            zip(w.stages,self.samples[1:],strict=True)),'Missing stage force')
                self.work += w.dt*sum(a*b[3] for a,b in zip((1,2,2,1),self.samples[1:],strict=True))/6
        return advance


def run(args):
    original,job,geometry,k = args
    floor = Floor(geometry,k)
    with patch.object(world,'contact',floor.boundary(world.contact)),patch.object(world,'_step',floor.observe(world._step)):
        cases.run((original,job))
    path = job[0]/runs.name(job[1])
    with path.with_suffix('.floor').open('x',encoding='utf8') as f:
        json.dump(dict(rows=floor.rows,powerErrorW=floor.error,plane=floor.plane,faultS=floor.fault,k=k),
                  f,allow_nan=False)


def generate(original,archive,folder):
    stamps = sources()
    geo = geometry(original,archive)
    hashes,grid,_ = runs.inputs()
    folder.mkdir()
    jobs = []
    for pose in PLAN['poses']:
        for k in PLAN['perFootNPerM']:
            if not k and pose!='stand':
                continue
            sub = folder/f'{pose}-{k}'
            sub.mkdir()
            for task in grid:
                kg,sign,dt = task[1][1][:3]
                if sign==0:
                    job = (sub,task,hashes,stamps,'shared')
                    jobs.append((original,job,geo[kg,dt,pose],k))
    require(len(jobs)==20,'Wrong comparison grid')
    jobs.sort(key=lambda arg:arg[1][1][1][1][2])
    with ProcessPoolExecutor(max_workers=12) as pool:
        list(pool.map(run,jobs,timeout=runs.PLAN['batchSeconds']))
    require(stamps==sources() and hashes==runs.inputs()[0],'Changed inputs')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['original','archive','folder']:
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.archive,args.folder)

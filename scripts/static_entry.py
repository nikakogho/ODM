"""Necessary whole-body pitch condition for a fixed-angle handoff from a virtual floor."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import level_hold as hold

h,read,require,ROOT = hold.h,hold.read,hold.require,hold.ROOT
base = h.base
V = base.V
OUTPUT = 'project/static-entry.json'
FRACTIONS = (0.,.25,.5,.75,.9,.95,1.)


def sources():
    return {**hold.sources(),'scripts/level_hold.py':sha256((ROOT/'scripts/level_hold.py').read_bytes()).hexdigest(),
            'scripts/static_entry.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def offset(pitch,remaining):
    # A vertical force F at z relative to the mass centre adds -z*F to pitch.
    if remaining==0:
        return None
    return 1000*pitch/remaining


def sample(original,cfg,kg,feet,tips,share):
    def forces(mm):
        start = h.run.inputs.adapt(*original,base.translate(cfg,mm))
        dyn,state,_,derived = start
        scene = dyn.i22b
        a = scene.i21.a5b
        kin = V._kinematics(a.body,state.body_state_26)
        full = base.forces(start,tips,base.wide.split)
        # Wall displacement is unchanged by scaling line forces at this fixed position.
        wall,loads,_ = base.wide.split(base.replace(scene,wall_stiffness_n_per_m=
                                      scene.wall_stiffness_n_per_m*base.PLAN['ratio']),kin,tips)
        pitch = share*full['pitchNm']+(1-share)*wall.moment_about_com_n_m[0]
        return wall.normal_n-share*full['lineN'],pitch,wall,loads,kin,derived['total_mass_kg']*a.gravity_m_per_s2
    if share:
        mm = base.balance(lambda x:forces(x)[0])
    else:
        # Back off to the first zero-depth position rather than picking a separated state.
        _,_,wall,_,kin,_ = forces(0)
        depth = max(v[2] for v in base.wide.model.world_points(kin,tips))-cfg['geometry']['wall_plane_z_m']
        require(abs(max(depth,0)-wall.penetration_m)<1e-9,'Unexpected lateral tilt')
        mm = -1000*depth
    residual,pitch,wall,loads,kin,weight = forces(mm)
    require(abs(residual)<1e-6 and abs(kin['com'][0])<1e-8,'Unexpected asymmetry or residual')
    R = hold.floor.frame.registration(kg)[0]
    B = np.array([V.rotate(kin['ql'],u) for u in np.eye(3)])
    feet_world = np.asarray(feet)@R.T@B+1000*np.asarray(kin['pjl'])
    require(np.max(abs(feet_world[:,:,1].min(1)))<1e-6,'Soles above or below plane')
    # The profile is symmetric. The two feet must have matching fore-aft support.
    intervals,relaxed = [],[]
    for foot in feet_world:
        z = foot[foot[:,1]<1e-6,2]-kin['com'][2]*1000
        intervals.append([float(z.min()),float(z.max())])
        # Counterexample to a point-contact interpretation. Allow any upward
        # pressure combination over vertices in a hypothetical 1 mm band.
        broad = foot[foot[:,1]<=1.,2]-kin['com'][2]*1000
        relaxed.append([float(broad.min()),float(broad.max())])
    np.testing.assert_allclose(*intervals,atol=1e-6,rtol=0)
    np.testing.assert_allclose(*relaxed,atol=1e-6,rtol=0)
    lo,hi = intervals[0]
    floor_force = weight*(1-share)
    required = offset(pitch,floor_force)
    error = max(0.,pitch-hi*floor_force/1000,lo*floor_force/1000-pitch)
    wide_error = max(0.,pitch-relaxed[0][1]*floor_force/1000,relaxed[0][0]*floor_force/1000-pitch)
    return dict(share=share,bandMm=relaxed[0],bandErrorNm=wide_error,bandPossible=wide_error<1e-6,moveMm=mm,loadsN=loads,wallN=wall.normal_n,groundN=floor_force,
                pitchNm=pitch,soleMm=[lo,hi],neededMm=required,unbalancedNm=error,
                pitchPossible=error<1e-6,allWallPoints=min(loads)>1e-6)


def report():
    identity = sources()
    shapes = hold.floor.shapes()
    p = h.run.inputs.p
    original = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))[:3]
    tips = tuple(map(tuple,read(h.entry.mid.source.OUTPUT)['meanTips']))
    runs = []
    with h.run.replay.inputs() as dirs:
        for kg in hold.PLAN['kg']:
            cfg = h.config(dirs['reference'],kg,.001)
            initial = h.run.inputs.adapt(*original,cfg)[1]
            for name in hold.PLAN['drawings']:
                feet = shapes[name]['dense']
                down = hold.elevation(cfg,kg,feet,[initial.body_state_26]).min()
                c = base.translate(cfg,0)
                c['geometry']['initial_com_world_m'][1] -= float(down)/1000
                results = [sample(original,c,kg,feet,tips,fraction) for fraction in FRACTIONS]
                runs.append(dict(kg=kg,profile=name,downMm=down,points=results))
    require(sources()==identity,'Changed inputs')
    return dict(sources=identity,cases=runs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')

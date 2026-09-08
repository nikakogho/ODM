"""Independent 3D force, slack, momentum and restart checks for optional engine."""
from dataclasses import asdict
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
import mujoco
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_fixed_material_engine as cable
from simulation.scripts.run_regression import manifest


def analytic(c,position):
    force=np.zeros_like(position); energy=0.
    for i,l0 in enumerate(c.reference_lengths):
        delta=position[i+1]-position[i]; length=np.linalg.norm(delta); extension=max(0.,length-l0)
        tension=c.ea/l0*extension; pair=tension*delta/length
        force[i]+=pair; force[i+1]-=pair; energy+=.5*c.ea/l0*extension**2
    return force,energy


def stores(c,data):
    pos=np.array(c.points)+data.qpos.reshape(-1,3); velocity=data.qvel.reshape(-1,3); masses=np.array(c.masses)
    momentum=np.sum(masses[:,None]*velocity,axis=0); angular=np.sum(np.cross(pos,masses[:,None]*velocity),axis=0)
    energy=.5*np.sum(masses[:,None]*velocity**2)+analytic(c,pos)[1]
    return momentum,angular,float(energy)


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args(); out=args.output
    if out.exists(): raise SystemExit('Refusing to overwrite spatial engine gate')
    out.mkdir(parents=True); before=manifest(); rng=np.random.default_rng(13308); cases=[]
    for index in range(40):
        n=int(rng.integers(2,9)); directions=rng.normal(size=(n-1,3)); directions/=np.linalg.norm(directions,axis=1)[:,None]
        rest=rng.uniform(.05,.2,n-1); lengths=rest*rng.uniform(.94,1.06,n-1)
        points=np.vstack((np.zeros(3),np.cumsum(directions*lengths[:,None],axis=0)))
        cases.append(cable.Cable(tuple(tuple(map(float,p)) for p in points),tuple(map(float,rest)),(0.,)*n,ea=2.5e6 if index%2 else 1e3))
    # Short freely moving, gently bent chain: no pinned/missing material mass.
    points=((0.,0.,0.),(.1,.01,0.),(.2,0.,.01),(.3,-.01,0.))
    lengths=tuple(float(np.linalg.norm(np.array(b)-a)/1.0001) for a,b in zip(points,points[1:]))
    dynamic=cable.Cable(points,lengths,(0.,)*4,ea=1000.)
    inputs={'cases':[asdict(c) for c in cases],'dynamic':asdict(dynamic),'mujoco':mujoco.__version__,'numpy':np.__version__,
            'source_manifest':before,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/'inputs.json').write_text(json.dumps(inputs,indent=2),encoding='utf-8'); rows=[]
    for c in cases:
        model=mujoco.MjModel.from_xml_string(cable.xml(c,1e-7)); data=mujoco.MjData(model); mujoco.mj_forward(model,data)
        expected,energy=analytic(c,np.array(c.points)); actual=data.qfrc_passive.reshape(-1,3)
        rows.append({'force_max_error':float(np.max(abs(actual-expected))),
                     'force_scale':float(max(1.,np.max(abs(expected)))),
                     'potential_error':float(abs(data.energy[0]-energy)),'mass_error':float(abs(sum(model.body_mass)-sum(c.masses)))})
    dynamic_rows=[]
    for dt in (2e-6,1e-6):
        model=mujoco.MjModel.from_xml_string(cable.xml(dynamic,dt)); data=mujoco.MjData(model)
        data.qvel[:]=np.tile((.1,-.2,.05),4); data.qvel[-3:]+=(.01,.005,-.002)
        initial=stores(dynamic,data); count=round(.001/dt); start=time.perf_counter()
        mujoco.mj_step(model,data,nstep=count//2)
        spec=mujoco.mjtState.mjSTATE_INTEGRATION; snapshot=np.zeros(mujoco.mj_stateSize(model,spec)); mujoco.mj_getState(model,data,snapshot,spec)
        mujoco.mj_step(model,data,nstep=count-count//2); elapsed=time.perf_counter()-start; final=stores(dynamic,data)
        resumed=mujoco.MjData(model); mujoco.mj_setState(model,resumed,snapshot,spec); mujoco.mj_forward(model,resumed)
        mujoco.mj_step(model,resumed,nstep=count-count//2)
        dynamic_rows.append({'dt':dt,'elapsed_s':elapsed,'linear_error':float(np.linalg.norm(final[0]-initial[0])),
                             'angular_error':float(np.linalg.norm(final[1]-initial[1])),'energy_error':final[2]-initial[2],
                             'restart_exact':bool(np.array_equal(data.qpos,resumed.qpos) and np.array_equal(data.qvel,resumed.qvel)),
                             'final_q':data.qpos.tolist(),'final_v':data.qvel.tolist(),'warnings':[int(w.number) for w in data.warning]})
    slack=cable.Cable(((0.,0.,0.),(.05,0.,0.)),(.1,),(0.,0.)); mod=mujoco.MjModel.from_xml_string(cable.xml(slack,1e-7)); dat=mujoco.MjData(mod); mujoco.mj_forward(mod,dat)
    gates={'sources_unchanged':before==manifest(),'random_3d_forces':all(r['force_max_error']<1e-9*r['force_scale'] for r in rows),
           'random_potential':all(r['potential_error']<1e-8 for r in rows),'mass_owned_once':all(r['mass_error']<1e-14 for r in rows),
           'slack_has_no_compression':bool(np.all(dat.qfrc_passive==0.) and dat.energy[0]==0.),
           'linear_momentum':max(r['linear_error'] for r in dynamic_rows)<1e-12,
           'angular_momentum':max(r['angular_error'] for r in dynamic_rows)<1e-12,
           'energy':max(abs(r['energy_error']) for r in dynamic_rows)<1e-8,
           'restart_exact':all(r['restart_exact'] for r in dynamic_rows),'no_warnings':all(not any(r['warnings']) for r in dynamic_rows)}
    report={'gates':gates,'bounded_probe_passed':all(gates.values()),'rows':rows,'dynamic':dynamic_rows,'R13_complete':False,
            'scope':'No contact, spool, guide or body; exact native force-law and free-flight checks only.'}
    (out/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8'); print(json.dumps(gates)); print(json.dumps(dynamic_rows))

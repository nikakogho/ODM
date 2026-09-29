"""Loaded planar guide equilibrium, not a qualified hardware/mission route."""
import argparse,hashlib,json,time
from pathlib import Path
from dataclasses import asdict
import numpy as np
from scipy.optimize import root
from experiments import variational_winding as w
from scripts import n09_mesh_contract as mesh,n09_guide_contact as guide,n04_model as a,artifact_json


def run(local_cells=16,free_cells=4,order=16,budget=180.):
    if not np.isfinite(budget) or not 0<budget<=600.:raise ValueError('Bounded guide equilibrium review budget')
    began=time.perf_counter();source={**a.source_manifest(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    partition=mesh.outlet_refined(local_cells,free_cells,.25,.5,19.9)
    m=w.Model(cells=partition.cells,ea=250000.,total_length=20.,outlet=(0.,0.,0.),
        mesh_offsets=partition.offsets_m,mesh_fractions=partition.length_fractions,mesh_domain=(.5,19.9))
    tension=1600.;K=1e8;R=.0525;entry=.04;radius=R-tension/(K*R)
    obstacle=(guide.Sphere((entry,radius,0.),R-m.diameter/2,K,0.),)
    q,v=w.initial(m,8.);knots=w.reference_knots(m,8.);stretch=1+tension/m.ea
    points=[]
    for arc in knots*stretch:
        if arc<=entry:p=(arc,0.,0.)
        elif arc<=entry+np.pi*radius/2:
            theta=-np.pi/2+(arc-entry)/radius;p=(entry+radius*np.cos(theta),radius+radius*np.sin(theta),0.)
        else:p=(entry+radius,radius+arc-entry-np.pi*radius/2,0.)
        points.append(p)
    q[7:7+3*m.cells]=np.asarray(points[1:]).ravel()
    indices=np.array([7+3*i+j for i in range(m.cells-1) for j in (0,1)])
    hs=np.diff(knots);calls=0
    def evaluate(x):
        nonlocal calls
        calls+=1
        if time.perf_counter()-began>budget:raise RuntimeError('Bounded guide equilibrium review budget')
        trial=q.copy();trial[indices]=x;pts=w.kinematics(m,trial)[3]
        edges=np.diff(pts,axis=0);length=np.linalg.norm(edges,axis=1)
        if min(length)<1e-10:raise ValueError('Collapsed guide segment')
        loads=m.ea*np.maximum(length/hs-1,0.);nodal=np.zeros_like(pts)
        f=loads[:,None]*edges/length[:,None];nodal[:-1]+=f;nodal[1:]-=f
        contact,H,U,info=guide.evaluate(m,trial,v,obstacle,order)
        force=contact.copy();force[7:7+3*m.cells]+=nodal[1:].ravel()
        energy=float(.5*m.ea*np.sum(hs*np.maximum(length/hs-1,0.)**2)+U)
        return trial,pts,force,energy,info,loads,nodal[0]+contact[:3]
    failure=None;sol=None
    try:
        sol=root(lambda x:evaluate(x)[2][indices]/tension,q[indices],tol=1e-10)
        result=evaluate(sol.x);residual=float(max(abs(result[2][indices])))
    except Exception as error:failure=repr(error);result=evaluate(q[indices]) if time.perf_counter()-began<budget else None;residual=None
    passed=bool(result is not None and residual is not None and residual<.001)
    receipt=dict(completed=failure is None,passed=passed,failure=failure,
        solver_success=bool(sol.success) if sol is not None else False,solver_message=str(sol.message) if sol is not None else None,
        local_cells=local_cells,free_cells=free_cells,quadrature_order=order,force_residual_N=residual,
        calls=calls,wall_s=time.perf_counter()-began,model=asdict(m),guides=[asdict(g) for g in obstacle],sources=source,
        scope='Planar fixed-end loaded spherical contact equilibrium only; no rolling groove, free-body or motion qualification')
    if result:
        state,pts,force,U,info,loads,outlet=result
        receipt.update(q=state,points=pts,endpoint_force_N=force[7+3*(m.cells-1):7+3*m.cells],outlet_force_N=outlet,
            guide_reaction_N=info['reaction_N'],penetration_m=info['penetration_m'],energy_J=U,segment_tension_N=loads,
            load_closure_N=float(np.linalg.norm(outlet+force[7+3*(m.cells-1):7+3*m.cells]+info['reaction_N'])))
        receipt['passed'] &= receipt['load_closure_N']<.001
    receipt['sources_unchanged']=source=={**a.source_manifest(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    return receipt


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--local-cells',type=int,default=16);p.add_argument('--free-cells',type=int,default=4)
    p.add_argument('--order',type=int,default=16);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    result=run(args.local_cells,args.free_cells,args.order);args.output.mkdir(parents=True)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('sources','model','guides','q','points','segment_tension_N')},flush=True)
    raise SystemExit(0 if result['passed'] and result['sources_unchanged'] else 1)

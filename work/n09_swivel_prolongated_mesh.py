"""Retry fine equilibrium from accepted coarse geometry, never a new trajectory.

Only initialization changes: piecewise-linear material-coordinate interpolation
preserves the coarse polygon and all non-cable coordinates. The original fine
equilibrium gates, dynamics, temporal ladder and spatial gates remain unchanged.
"""
import argparse,hashlib,json
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
from scripts import artifact_json
from work import n09_swivel_final_mesh as final


def prolongate(coarse, fine, state):
    w=final.old.base.a.w;cm=coarse.mechanical;fm=fine.mechanical
    a=asdict(cm);b=asdict(fm)
    for key in ('cells','mesh_offsets','mesh_fractions'):a.pop(key);b.pop(key)
    if a!=b:raise ValueError('Only the spatial partition may change')
    q=np.asarray(state.drive.q);v=np.asarray(state.drive.v)
    if np.any(v):raise ValueError('Static zero-velocity parent required')
    points=w.kinematics(cm,q)[3];old=w.reference_knots(cm,q[6]);new=w.reference_knots(fm,q[6])
    if old[0]!=new[0] or old[-1]!=new[-1]:raise ValueError('Same material endpoints required')
    nodes=np.column_stack([np.interp(new[1:],old,points[:,i]) for i in range(3)])
    result=np.r_[q[:7],nodes.ravel(),q[7+3*cm.cells:]]
    w.validate(fm,result,np.zeros(fm.size))
    # The refined knots must include every old knot for polygon preservation.
    back=np.column_stack([np.interp(old,new,np.vstack((points[0],nodes))[:,i]) for i in range(3)])
    if np.max(abs(back-points))>1e-12:raise ValueError('Coarse material polygon not preserved')
    return replace(state,drive=replace(state.drive,q=tuple(result),v=tuple(np.zeros(fm.size))))


def run(parent,static,output,direct_initialization=False):
    original=final.old.base.probe.initial.seed
    original_solve=final.old.base.probe.initial.solve
    coarse,env,state,fixed=final.old.load(static,100)
    digest=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    def seed(*args,**kwargs):
        c,m,e,s,f,r=original(*args,**kwargs)
        if m.mechanical.cells!=196:return c,m,e,s,f,r
        # Environment embeds its model, so compare all external constitutive
        # fields and geometry separately from the changed spatial partition.
        ce=asdict(env);fe=asdict(e)
        def without_model(value):
            if isinstance(value,dict):return {k:without_model(v) for k,v in value.items() if k not in ('model','mechanical')}
            if isinstance(value,(list,tuple)):return [without_model(v) for v in value]
            return value
        if without_model(ce)!=without_model(fe):raise ValueError('Coarse and fine external environment differs')
        s=prolongate(coarse,m,state)
        r.update(initialization='accepted100_polygon_prolongation',initialization_source_sha256=digest,coarse_static_sha256=hashlib.sha256((static/'100.json').read_bytes()).hexdigest())
        return c,m,e,s,f,r
    final.old.base.probe.initial.seed=seed
    def solve(m,e,s,fixed,**kwargs):
        # The trajectory already uses this previously equivalence-checked
        # constrained formulation. Use it for the acceleration gate too; the
        # old low-rank free-plus-reaction projection loses digits at fine mesh.
        with final.old.base.response.installed():end,receipt=original_solve(m,e,s,fixed,**kwargs)
        q=np.asarray(end.drive.q);v=np.asarray(end.drive.v);a=final.old.base.a
        y,rhs,_=a.d.interval(m,end.drive,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True)
        prior=rhs(y)[rhs.coordinate_count:2*rhs.coordinate_count]
        with final.old.base.response.installed():actual=rhs(y)[rhs.coordinate_count:2*rhs.coordinate_count]
        prepared=final.old.base.tangent.Prepared(m,e,end.drive,fixed)
        force=prepared.force(q,v,end.drive.circuit[0]);M,_,_=prepared.metric(q)
        residual=float(np.max(abs(M@actual-force)))
        receipt.update(initialization_response='same direct constrained response as actual trajectory',old_projection_acceleration_max=float(np.max(abs(prior))),direct_acceleration_max=float(np.max(abs(actual))),direct_equation_residual_N=residual)
        receipt['passed'] &= residual<=1e-7
        print({k:v for k,v in receipt.items() if k not in ('history','receiver_N')},flush=True)
        return end,receipt
    if direct_initialization:final.old.base.probe.initial.solve=solve
    try:result=final.run(parent,static,output)
    finally:
        final.old.base.probe.initial.seed=original;final.old.base.probe.initial.solve=original_solve
    result['initialization_source']={str(Path(__file__)):digest}
    result['initialization_source_unchanged']=digest==hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result['passed'] &= result['initialization_source_unchanged']
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('static',type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--direct-initialization',action='store_true');a=p.parse_args();raise SystemExit(0 if run(a.parent,a.static,a.output,a.direct_initialization)['passed'] else 1)

"""One independent energy-minimization check of the unresolved 30-degree branch.

Same supported hardware and conservative force law. An optimizer path is not
a physical manoeuvre, nor does force balance prove nonlinear retention.
"""
from dataclasses import replace
from pathlib import Path
import argparse,hashlib,json,time
import numpy as np
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation
from experiments import variational_compiled as compiled
from scripts import artifact_json,n09_held_tangent as tangent
from work import n09_branch_matrix_probe as loader,n09_offaxis_audit as audit


def gradient_check(fun,x,directions,step=1e-6):
    value,gradient=fun(x);rows=[]
    for direction in directions:
        direction=np.asarray(direction);direction=direction/np.linalg.norm(direction)
        finite=(fun(x+step*direction)[0]-fun(x-step*direction)[0])/(2*step)
        analytic=float(gradient@direction);gate=.001+1e-5*abs(analytic)
        rows.append(dict(finite=finite,analytic=analytic,error=abs(finite-analytic),gate=gate,passed=abs(finite-analytic)<=gate))
    return dict(rows=rows,passed=all(r['passed'] for r in rows))


def equilibrium_ok(force_residual,acceleration):
    return bool(force_residual<=.001 and acceleration<=1e-4)


def main():
    p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--seed',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh independent diagnostic required')
    old,m,e,template,fixed=loader.load(args.fixture);a=loader.cp.a;mm=m.mechanical
    saved=json.loads(args.seed.read_text());before=a.source_manifest()
    if saved['protocol']['sources']!=before or not saved['sources_unchanged']:raise ValueError('Unchanged seed physics required')
    if saved['protocol']['input_sha256']!=hashlib.sha256(args.fixture.read_bytes()).hexdigest():raise ValueError('Exact fixture required')
    seed=next(row for row in saved['rows'] if row['angle_deg']==25 and row['converged'] and row['within_brake_capacity'])
    s=a.restart.restore(loader.cp.legacy.native_template(replace(template,modes=(0,0))),old['equilibrium_state'])
    s=replace(s,drive=replace(s.drive,mode='both',isolated=True),modes=(0,0));v=np.zeros(mm.size)
    original=np.asarray(s.drive.q);q=np.asarray(seed['q']).copy();began=time.perf_counter();args.output.mkdir()
    protocol=dict(scope=__doc__,fixture_sha256=hashlib.sha256(args.fixture.read_bytes()).hexdigest(),
        seed_sha256=hashlib.sha256(args.seed.read_bytes()).hexdigest(),sources=before,
        driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),audit_sha256=hashlib.sha256(Path(audit.__file__).read_bytes()).hexdigest(),
        maximum_minimizer_iterations=800,maximum_polish_iterations=30,budget_s=300.,force_gate_N=.001,acceleration_gate_m_s2=1e-4,
        target_angle_deg=30.,seed_angle_deg=25.)
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    free=int(np.flatnonzero(np.asarray(mm.mesh_fractions)>0)[0]-1)
    exit=a.w.kinematics(mm,original)[3][free];R,_=a.w.rotation(original[3:6]);axis=R@np.asarray(mm.guide_axis)
    rotate=np.cross([0.,1.,0.],axis);rotate/=np.linalg.norm(rotate)
    U=Rotation.from_rotvec(np.radians(5)*rotate).as_matrix()
    for i in range(free,mm.cells):q[7+3*i:10+3*i]=exit+U@(q[7+3*i:10+3*i]-exit)
    anchor=exit+Rotation.from_rotvec(np.radians(30)*rotate).apply(np.asarray(e.base.springs[-1].a.position)-exit)
    spring=replace(e.base.springs[-1],a=replace(e.base.springs[-1].a,position=tuple(anchor)))
    e=replace(e,base=replace(e.base,springs=(*e.base.springs[:-1],spring)))
    positions=np.r_[1,np.arange(7,7+3*mm.cells),mm.size-7];params=compiled.parameters(mm);history=[];failure=None
    def budget():
        if time.perf_counter()-began>300:raise RuntimeError('Independent static minimum review budget')
    def force(z):
        budget();acc,M=compiled.evaluate_raw(params,z,v,e(z,v)[0]);return (M@acc)[positions],M
    def stiffness(z):
        f,M=force(z);active,K,_=tangent.mechanical_blocks(m,e,replace(s.drive,q=tuple(z)),fixed,guide_derivative='local')
        ix=[list(active).index(i) for i in positions]
        return f,(M[np.ix_(active,active)]@K)[np.ix_(ix,ix)]
    result=dict(protocol=protocol,physical_retention_qualified=False,converged=False)
    try:
        f,D=stiffness(q);scale=1/np.sqrt(np.maximum(np.abs(np.diag(D)),1.));origin=q.copy()
        def objective(x):
            z=origin.copy();z[positions]+=scale*x;f,_=force(z)
            potential=float(compiled.potential(params,z)+e.potential(z))
            return potential,-f*scale
        zero=np.zeros(len(positions));rng=np.random.default_rng(930)
        check=gradient_check(objective,zero,rng.normal(size=(8,len(positions))),step=1e-4)
        result['gradient_check']=check
        if not check['passed']:raise RuntimeError('Potential/force gradient mismatch')
        def callback(x):
            budget();value,grad=objective(x);history.append(dict(iteration=len(history)+1,potential_J=value,scaled_gradient=float(max(abs(grad)))))
        answer=minimize(objective,zero,jac=True,method='L-BFGS-B',callback=callback,
            options=dict(maxiter=800,maxls=40,maxcor=50,ftol=1e-15,gtol=1e-9))
        q=origin.copy();q[positions]+=scale*answer.x
        result['minimizer']=dict(success=bool(answer.success),message=str(answer.message),iterations=answer.nit,function_evaluations=answer.nfev,history=history)
        polish=[]
        for i in range(30):
            f,D=stiffness(q);polish.append(float(max(abs(f))))
            drive=replace(s.drive,q=tuple(q),mode='brake')
            y,rhs,_=a.d.interval(m,drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
            acceleration=float(max(abs(rhs(y)[rhs.coordinate_count:2*rhs.coordinate_count])))
            if equilibrium_ok(max(abs(f)),acceleration):break
            delta=np.linalg.solve(D,-f)
            for power in range(14):
                trial=q.copy();trial[positions]+=delta*2.**(-power)
                if np.linalg.norm(force(trial)[0])<np.linalg.norm(f):q=trial;break
            else:break
        f,_=force(q);drive=replace(s.drive,q=tuple(q),mode='brake')
        y,rhs,_=a.d.interval(m,drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
        acceleration=float(max(abs(rhs(y)[rhs.coordinate_count:2*rhs.coordinate_count])))
        result.update(polish_residuals_N=polish,force_residual_N=float(max(abs(f))),acceleration_m_s2=acceleration,
            converged=equilibrium_ok(max(abs(f)),acceleration),brake_reaction_Nm=rhs.last_reactions.get('brake'),
            within_brake_capacity=abs(rhs.last_reactions.get('brake',float('inf')))<=145.)
        result['contact']=audit.metrics(m,e,dict(q=q,converged=result['converged'],within_brake_capacity=result['within_brake_capacity']))
    except Exception as exc:failure=repr(exc)
    result.update(q=q,receiver_anchor_m=anchor,failure=failure,wall_s=time.perf_counter()-began,sources_unchanged=before==a.source_manifest())
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps({k:v for k,v in result.items() if k not in ('protocol','q','contact','minimizer')}),flush=True)


if __name__=='__main__':main()

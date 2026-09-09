"""Frozen coupled rope/carrier/relative-rotor impulse checks; no time evolution."""
import argparse
import hashlib
from pathlib import Path
import sys
import numpy as np
from scipy import sparse
import clarabel
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import check_r13_moving_contact_ports as ports
from simulation.src.odm_sim.r13_reporting import dumps


def momentum(v,points,masses,center,offset,body_mass,Ib,rotor_mass,Ir,axis):
    count=len(points); rope=v[:3*count].reshape(-1,3); V=v[3*count:3*count+3]; omega=v[3*count+3:3*count+6]; spin=v[-1]
    rotor_v=V+np.cross(omega,offset)
    linear=np.sum(masses[:,None]*rope,axis=0)+body_mass*V+rotor_mass*rotor_v
    angular=np.cross(points,masses[:,None]*rope).sum(axis=0)+np.cross(center,body_mass*V)+Ib@omega
    angular+=np.cross(center+offset,rotor_mass*rotor_v)+Ir@(omega+spin*axis)
    return linear,angular


def projected_solve(W,q,bounds):
    values=np.zeros(len(q)); count=len(bounds)
    lipschitz=np.array([max(np.linalg.eigvalsh(W[2*i:2*i+2,2*i:2*i+2])) for i in range(count)])
    for iteration in range(10000):
        for i in range(count):
            part=slice(2*i,2*i+2); gradient=W[part]@values+q[part]
            candidate=values[part]-gradient/lipschitz[i]; norm=np.linalg.norm(candidate)
            if norm>bounds[i]: candidate*=bounds[i]/norm
            values[part]=candidate
        residual=0.
        for i in range(count):
            part=slice(2*i,2*i+2); candidate=values[part]-(W[part]@values+q[part])/lipschitz[i]
            norm=np.linalg.norm(candidate)
            if norm>bounds[i]: candidate*=bounds[i]/norm
            residual=max(residual,np.linalg.norm(candidate-values[part])*lipschitz[i])
        if residual<1e-12: return values,residual,iteration+1
    raise RuntimeError('projected coupled solve did not converge')


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); p.add_argument('--regularization',type=float,default=1e-8); a=p.parse_args(); out=a.output
    if out.exists(): raise SystemExit('Refusing to overwrite moving impulse checks')
    out.mkdir(parents=True); rng=np.random.default_rng(131306); rows=[]
    for case in range(20):
        center=rng.normal(size=3); offset=rng.normal(size=3)*.1; guide=center+offset; axis=np.array([0.,0.,1.])
        angles=np.linspace(0.,1.,5); points=guide+np.column_stack((.0325*np.cos(angles),.0325*np.sin(angles),.001*angles))
        weights=np.full(4,.5); J3,locations=ports.ports(points,weights,center,guide,axis)
        J=np.zeros((8,22))
        for i in range(4):
            n=locations[i]-guide; n[2]=0.; n/=np.linalg.norm(n)
            basis=np.array([[-n[1],n[0],0.],[0.,0.,1.]])
            J[2*i:2*i+2]=basis@J3[3*i:3*i+3]
        masses=np.full(5,.001); bm=120.; rm=2.; Ib=np.diag([8.,7.,4.]); Ir=np.diag([.02,.02,.03])
        M=ports.mass_matrix(masses,bm,Ib,rm,Ir,offset,axis); v=rng.normal(size=22); mobility=J@np.linalg.solve(M,J.T); q=J@v
        bounds=rng.uniform(.00001,.0001,4); scale=max(bounds); cost=max(max(abs(q))*scale,max(np.diag(mobility))*scale**2)
        A=sparse.lil_matrix((12,8)); b=np.zeros(12)
        for i in range(4): A[3*i+1,2*i]=-1.; A[3*i+2,2*i+1]=-1.; b[3*i]=bounds[i]/scale
        settings=clarabel.DefaultSettings(); settings.verbose=False; settings.tol_gap_abs=1e-12; settings.tol_gap_rel=1e-12; settings.tol_feas=1e-12
        settings.static_regularization_constant=a.regularization
        solution=clarabel.DefaultSolver(sparse.triu(sparse.csc_matrix(mobility*scale**2/cost)).tocsc(),q*scale/cost,A.tocsc(),b,[clarabel.SecondOrderConeT(3)]*4,settings).solve()
        oracle=np.array(solution.x)*scale
        impulse,residual,iterations=projected_solve(mobility,q,bounds); updated=v+np.linalg.solve(M,J.T@impulse)
        p0,h0=momentum(v,points,masses,center,offset,bm,Ib,rm,Ir,axis); p1,h1=momentum(updated,points,masses,center,offset,bm,Ib,rm,Ir,axis)
        heat=.5*(v@M@v-updated@M@updated); work=-impulse@(J@(.5*(v+updated)))
        rows.append({'case':case,'status':str(solution.status),'primal_residual':solution.r_prim,'dual_residual':solution.r_dual,
            'owned_solver_residual':residual,'owned_solver_iterations':iterations,'oracle_impulse_difference':float(max(abs(impulse-oracle))),
            'duality_gap':abs(solution.obj_val-solution.obj_val_dual),'heat':heat,'impulse_work_error':abs(float(heat-work)),
            'linear_momentum_error':float(np.linalg.norm(p1-p0)),'angular_momentum_error':float(np.linalg.norm(h1-h0)),
            'bound_excess':float(max(np.linalg.norm(impulse.reshape(-1,2),axis=1)-bounds))})
    gates={'owned_solver_convergence':all(r['owned_solver_residual']<1e-12 for r in rows),'passivity':min(r['heat'] for r in rows)>=-1e-12,
           'impulse_work':max(r['impulse_work_error'] for r in rows)<1e-10,'linear_momentum':max(r['linear_momentum_error'] for r in rows)<1e-10,
           'angular_momentum':max(r['angular_momentum_error'] for r in rows)<1e-10,'friction_bounds':max(r['bound_excess'] for r in rows)<1e-12}
    report={'rows':rows,'gates':gates,'passed':all(gates.values()),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'ports_sha256':hashlib.sha256(Path(ports.__file__).read_bytes()).hexdigest(),'clarabel':clarabel.__version__,'regularization':a.regularization,
            'oracle_all_solved':all(r['status']=='Solved' for r in rows),
            'scope':'Owned projected solver checked by physical residuals; oracle reduced statuses retained. Frozen impulse only; prescribed normal budgets, no moving geometry integration or hardware radius validation.'}
    (out/'summary.json').write_text(dumps(report)); print(dumps(gates))

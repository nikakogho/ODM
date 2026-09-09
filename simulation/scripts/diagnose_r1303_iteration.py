"""Resume a retained Newton iterate, without accepting a physical trajectory."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.r13_monolithic_coulomb import evaluate_state,contact_scaling
from simulation.scripts.r13_monolithic_jacobian import solve,NewtonFailure
from simulation.scripts.r13_radau_rotor import Model
from simulation.scripts.run_regression import manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('report','fixture','output'): p.add_argument('--'+name,type=Path,required=True)
    args=p.parse_args()
    if args.output.exists(): p.error('Refusing overwrite')
    raw=args.report.read_bytes(); fixture_raw=args.fixture.read_bytes()
    rows=json.loads(raw)['rows']; row=next(r for r in rows if r['mesh']==256 and r['dt']==5e-6 and r['failure'])
    f=next(r for r in json.loads(fixture_raw)['rows'] if r['mesh']==256)
    rest=np.array(f['reference_lengths']); initial=np.array(f['positions']); mass=np.zeros(len(initial))
    mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest; mass[[0,-1]]+=.01
    external=np.zeros_like(initial); external[-1]=40*(initial[-1]-initial[-2])/np.linalg.norm(initial[-1]-initial[-2])
    model=Model(rest,mass,pinned=(0,),external_forces=external)
    x=np.array(row['final_positions']); v=np.array(row['final_velocity']); dt=row['dt']
    inverse=1/mass; inverse[0]=0; pinned=np.zeros(len(x),dtype=bool); pinned[0]=True
    rho=contact_scaling(x,rest,inverse,model.inertia,model.stiffness,model.radius)
    torque=5*np.sin(np.pi*(len(row['trace'])+1)*dt/row['duration'])**2
    before=manifest(); started=time.perf_counter(); calls=0
    def fun(z):
        nonlocal calls
        calls+=1
        if time.perf_counter()-started>180: raise TimeoutError('Diagnostic 180 second budget')
        return evaluate_state(z,x,v,rest,mass,inverse,model.inertia,model.ea,model.stiffness,model.radius,model.mu,external,pinned,rho,dt,torque,row['omega'])[0]
    z=np.array(row['failure_witness']['iterate']); residual=fun(z)
    entries=[dict(batch=0,maximum=float(max(abs(residual))),norm=float(np.linalg.norm(residual)),witness_difference=float(max(abs(residual-np.array(row['failure_witness']['residual'])))))]
    accepted=False
    for batch in range(1,5):
        try:
            result=solve(fun,z,x,dt,rest,model.radius,model.stiffness,model.inertia,rho,1e-9,pinned=pinned,inverse=inverse,mu=model.mu)
            z=result.x; accepted=True; failure=None
        except NewtonFailure as exc: z=exc.witness['iterate']; failure=str(exc)
        except TimeoutError as exc:
            entries.append(dict(batch=batch,failure=str(exc))); break
        residual=fun(z); entries.append(dict(batch=batch,maximum=float(max(abs(residual))),norm=float(np.linalg.norm(residual)),failure=failure))
        if accepted: break
    result=dict(root_found=accepted,batches=entries,calls=calls,elapsed_s=time.perf_counter()-started,
                source_manifest=before,sources_unchanged=before==manifest(),
                inputs={str(args.report):hashlib.sha256(raw).hexdigest(),str(args.fixture):hashlib.sha256(fixture_raw).hexdigest()},
                scope='Algebraic continuation from a rejected iterate only; no accepted trajectory or revised runtime budget.')
    args.output.mkdir(parents=True); (args.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('source_manifest','inputs')},indent=2))


if __name__=='__main__': main()

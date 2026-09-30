"""Local conservative stability of one supported saved off-axis equilibrium.

Only existing free translational DOFs; attitudes, material and supports held.
Positive stiffness is not finite-disturbance retention or free-body stability.
"""
from dataclasses import replace
from pathlib import Path
import argparse,hashlib,json,time
import numpy as np
from scipy.linalg import eigh
from experiments import variational_compiled as compiled
from scripts import artifact_json,n09_held_tangent as tangent
from work import n09_branch_matrix_probe as loader


def modes(stiffness,mass):
    if not np.all(np.isfinite(stiffness)) or not np.all(np.isfinite(mass)):raise ValueError('Finite matrices required')
    asym=float(np.linalg.norm(stiffness-stiffness.T)/max(1.,np.linalg.norm(stiffness)))
    if asym>1e-6:raise ValueError('Conservative stiffness symmetry failed')
    values,vectors=eigh((stiffness+stiffness.T)/2,mass)
    return values,vectors,asym


def main():
    p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--state',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh stability audit required')
    old,m,e,s,fixed=loader.load(args.fixture);saved=json.loads(args.state.read_text());a=loader.cp.a;before=a.source_manifest()
    if not saved['converged'] or not saved['within_brake_capacity'] or not saved['sources_unchanged'] or saved['protocol']['sources']!=before:raise ValueError('Admissible source-bound equilibrium required')
    if saved['protocol']['fixture_sha256']!=hashlib.sha256(args.fixture.read_bytes()).hexdigest():raise ValueError('Exact fixture required')
    args.output.mkdir();began=time.perf_counter();mm=m.mechanical;q=np.asarray(saved['q']);v=np.zeros(mm.size)
    spring=replace(e.base.springs[-1],a=replace(e.base.springs[-1].a,position=tuple(saved['receiver_anchor_m'])))
    e=replace(e,base=replace(e.base,springs=(*e.base.springs[:-1],spring)));state=replace(s.drive,q=tuple(q),v=tuple(v),mode='both')
    positions=np.r_[1,np.arange(7,7+3*mm.cells),mm.size-7];params=compiled.parameters(mm)
    protocol=dict(scope=__doc__,input_sha256=hashlib.sha256(args.state.read_bytes()).hexdigest(),sources=before,
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),stiffness_asymmetry_gate=1e-6,
        potential_curvature_steps_m=[1e-4,5e-5,2.5e-5],curvature_gate='0.01 N/m + 2% of tangent curvature at smallest step',
        negative_eigenvalue_gate_s2=-1e-5,mode_count_for_independent_check=3,investigation_budget_s=180.)
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    result=dict(protocol=protocol,physical_retention_qualified=False);failure=None
    try:
        active,K,_=tangent.mechanical_blocks(m,e,state,fixed,guide_derivative='local');M=compiled.mass(params,q)
        ix=[list(active).index(i) for i in positions];H=-(M[np.ix_(active,active)]@K)[np.ix_(ix,ix)];B=M[np.ix_(positions,positions)]
        values,vectors,asym=modes(H,B)
        def potential(z):
            if time.perf_counter()-began>180:raise RuntimeError('Static stability review budget')
            return float(compiled.potential(params,z)+e.potential(z))
        U=potential(q);checks=[]
        for i in range(3):
            direction=vectors[:,i]/np.linalg.norm(vectors[:,i]);target=float(direction@H@direction);rows=[]
            for step in protocol['potential_curvature_steps_m']:
                dq=np.zeros(mm.size);dq[positions]=direction*step;value=(potential(q+dq)-2*U+potential(q-dq))/step**2
                rows.append(dict(step_m=step,curvature_N_m=value,error=abs(value-target)))
            gate=.01+.02*abs(target);checks.append(dict(mode=i,tangent_curvature_N_m=target,rows=rows,gate_N_m=gate,passed=rows[-1]['error']<=gate))
        result.update(eigenvalues_s2=values,lowest_frequencies_Hz=np.sqrt(np.maximum(values[:10],0))/(2*np.pi),
            lowest_modes=vectors[:,:3],position_indices=positions,stiffness_asymmetry=asym,independent_curvature_checks=checks,
            no_resolved_negative_mode=bool(values[0]>=-1e-5),strict_positive_stiffness=bool(values[0]>1e-5),
            checks_passed=all(r['passed'] for r in checks))
    except Exception as exc:failure=repr(exc)
    result.update(failure=failure,wall_s=time.perf_counter()-began,sources_unchanged=before==a.source_manifest())
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps({k:v for k,v in result.items() if k not in ('protocol','lowest_modes','eigenvalues_s2')}),flush=True)


if __name__=='__main__':main()

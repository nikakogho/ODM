"""Loaded free-yaw stability and impulse probe, with explicit supports.

This is one held-material/isolated-drive disturbance, not a retrieval mission,
free suspended body, keeper qualification, or manufacturing load approval.
"""
from dataclasses import replace,asdict
from pathlib import Path
import argparse,json,hashlib,time
import numpy as np
from scipy.linalg import eigh
from experiments import variational_compiled as compiled
from scripts import artifact_json,n05_stiff_interval as stiff,n09_routed_checkpoint as legacy,n09_rolling_guide as guide
from work import n09_swivel_loaded_initial as initial
a=initial.a


def load(path):
    saved=json.loads(path.read_text())
    if not saved.get('completed') or not saved.get('sources_unchanged') or saved['sources']!=initial.sources():raise ValueError('Fresh successful source-bound swivel equilibrium required')
    c=saved['input'];m,e,s,r=a.build(c)
    if artifact_json.normalize(asdict(m))!=saved['model']:raise ValueError('Model/config mismatch')
    receiver=a.e.Spring(a.e.Point('world',(0.,0.,0.)),a.e.Point('hook'),0.,100000.,100.)
    e=replace(e,base=replace(e.base,springs=(*e.base.springs,receiver),dissipation=replace(e.base.dissipation,strain_viscosity=20.)))
    e=a.restart.restore(legacy.native_template(e),saved['environment'])
    s=a.restart.restore(legacy.native_template(replace(s,modes=(2,0))),saved['state'])
    if s.modes!=(2,0) or s.drive.mode!='brake':raise ValueError('Brake-held, open-clutch state required')
    a.d.validate(m,s.drive)
    expected_fixed=(0,2,3,4,5,m.mechanical.size-8,m.mechanical.size-6,m.mechanical.size-5,m.mechanical.size-4,m.mechanical.size-3)
    if saved['fixed']!=list(expected_fixed):raise ValueError('Supported fixture mismatch')
    return c,m,e,s,expected_fixed


def stability(m,e,s):
    mm=m.mechanical;q=np.array(s.drive.q);v=np.zeros(mm.size);params=compiled.parameters(mm)
    indices=np.r_[1,np.arange(7,7+3*mm.cells),mm.size-7,mm.swivel_index];scale=np.ones(len(indices));scale[-1]=1/.03
    began=time.perf_counter()
    def force(z):
        if time.perf_counter()-began>300:raise RuntimeError('Loaded yaw stiffness review budget including compilation')
        acc,M=compiled.evaluate_raw(params,z,v,e(z,v)[0]);return (M@acc)[indices]*scale
    matrices=[]
    for h in (1e-7,5e-8):
        H=np.empty((len(indices),len(indices)))
        for j,index in enumerate(indices):
            plus=q.copy();minus=q.copy();plus[index]+=h*scale[j];minus[index]-=h*scale[j]
            H[:,j]=-(force(plus)-force(minus))/(2*h)
        matrices.append(H)
    H=matrices[-1];M=compiled.mass(params,q)[np.ix_(indices,indices)]*scale[:,None]*scale[None,:]
    asym=np.linalg.norm(H-H.T)/np.linalg.norm(H);values,vectors=eigh((H+H.T)/2,M)
    values0=eigh((matrices[0]+matrices[0].T)/2,M,eigvals_only=True)
    U=lambda z:float(compiled.potential(params,z)+e.potential(z));u0=U(q);checks=[]
    for i in range(3):
        vector=vectors[:,i]/np.linalg.norm(vectors[:,i]);curvature=float(vector@H@vector);rows=[]
        for h in (1e-5,5e-6,2.5e-6):
            plus=q.copy();minus=q.copy();plus[indices]+=scale*vector*h;minus[indices]-=scale*vector*h
            actual=(U(plus)-2*u0+U(minus))/h**2;rows.append(dict(step_m_equivalent=h,value=actual,error=abs(actual-curvature)))
        gate=.02+.02*abs(curvature);checks.append(dict(mode=i,expected=curvature,rows=rows,gate=gate,passed=rows[-1]['error']<=gate))
    eigen_error=max(abs(values[:5]-values0[:5])/np.maximum(1.,abs(values[:5])))
    return dict(stiffness_asymmetry=float(asym),lowest_eigenvalues_s2=values[:10],lowest_frequencies_Hz=np.sqrt(np.maximum(0,values[:10]))/(2*np.pi),
        derivative_refinement_lowest_five_relative_error=float(eigen_error),curvature_checks=checks,wall_s=time.perf_counter()-began,
        passed=bool(asym<=1e-6 and eigen_error<=.01 and values[0]>1e-5 and all(r['passed'] for r in checks)))


def probe(m,e,s,fixed,tolerance,duration=.02,method='Radau'):
    mm=m.mechanical;v=np.array(s.drive.v);v[mm.swivel_index]=1.
    start=replace(s,drive=replace(s.drive,v=tuple(v)),modes=(2,0));state=start;base=a.energy(m,e,start);rows=[];samples=[asdict(start)];began=time.perf_counter();failure=None
    def diagnostic(d):
        _,_,_,contact=guide.evaluate(mm,np.array(d.q),np.array(d.v),e.guide,e.order)
        return dict(energy_error_J=abs(a.energy(m,e,replace(state,drive=d))-base),yaw_rad=d.q[mm.swivel_index],yaw_rate_rad_s=d.v[mm.swivel_index],
            guide_load_N=float(np.linalg.norm(contact['owner_reaction_N'])),penetration_m=contact['penetration_m'],person_speed_m_s=d.v[mm.size-7])
    try:
        while state.drive.time<duration-1e-12:
            state,row=stiff.advance(m,e,state,min(.02,duration-state.drive.time),fixed=fixed,clutch_capacity=0.,brake_capacity=145.,isolated=True,
                tolerance=tolerance,maximum_step=.001,mechanical_jacobian='finite',diagnostics=diagnostic,method=method,
                sample_times=np.linspace(0,min(.02,duration-state.drive.time),21)[1:],on_sample=lambda x:samples.append(asdict(x)))
            rows.append(row);print(dict(tolerance=tolerance,time=state.drive.time,calls=row['calls'],energy=row['energy_error_J']),flush=True)
            if row['event']:raise RuntimeError('Event requires explicit continuation: '+row['event'])
    except Exception as error:failure=repr(error)
    peaks={}
    for row in rows:
        for k,val in row['accepted_midpoint_diagnostic_peaks'].items():peaks[k]=max(peaks.get(k,0.),val)
    gate=1e-6+1e-5*max(1.,state.drive.environment_heat)
    return dict(tolerance=tolerance,method=method,completed=failure is None,final_time_s=state.drive.time,failure=failure,initial_state=asdict(start),final_state=asdict(state),
        samples=samples,intervals=rows,peaks=peaks,energy_gate_J=gate,energy_passed=peaks.get('energy_error_J',float('inf'))<=gate,wall_s=time.perf_counter()-began)


def main():
    p=argparse.ArgumentParser();p.add_argument('--initial',type=Path,required=True);p.add_argument('--generate-initial',action='store_true');p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh loaded probe required')
    if args.generate_initial:
        if args.initial.exists():raise ValueError('Fresh initial path required')
        before=initial.sources();c,m,e,s,fixed,report=initial.seed();s,equilibrium=initial.solve(m,e,s,fixed)
        fresh=dict(scope=initial.__doc__,sources=before,sources_unchanged=before==initial.sources(),completed=equilibrium['passed'],
            input=c,model=asdict(m),environment=asdict(e),state=asdict(s),fixed=fixed,report=report,equilibrium=equilibrium,retention_qualified=False,dynamic_qualification=False)
        args.initial.parent.mkdir(parents=True,exist_ok=True);args.initial.write_text(artifact_json.dumps(fresh),encoding='utf-8')
    args.output.mkdir();before=initial.sources();protocol=dict(scope=__doc__,sources=before,driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        input_sha256=hashlib.sha256(args.initial.read_bytes()).hexdigest(),impulse_initial_yaw_rate_rad_s=1.,duration_s=.02,tolerances=[1e-7,1e-8],
        history_angle_gate_rad=1e-5,history_yaw_rate_gate_rad_s=1e-3,history_node_gate_m=1e-5,stiffness_asymmetry_gate=1e-6)
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8');result=dict(protocol=protocol,passed=False)
    try:
        c,m,e,s,fixed=load(args.initial);result['stability']=stability(m,e,s);print(artifact_json.dumps(result['stability']),flush=True)
        (args.output/'stability.json').write_text(artifact_json.dumps(result['stability']),encoding='utf-8')
        if not result['stability']['passed']:raise RuntimeError('Static stability qualification failed; motion probe not credited')
        cases=[]
        for tol in protocol['tolerances']:
            row=probe(m,e,s,fixed,tol);cases.append(row)
            (args.output/('probe-'+str(tol)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
            if not row['completed'] or not row['energy_passed']:break
        result['cases']=[{k:v for k,v in row.items() if k not in ('samples','initial_state','final_state','intervals')} for row in cases]
        if len(cases)==2 and all(r['completed'] and r['energy_passed'] for r in cases):
            A=cases[0]['samples'];B=cases[1]['samples'];mm=m.mechanical
            if len(A)!=len(B) or any(abs(x['drive']['time']-y['drive']['time'])>1e-12 for x,y in zip(A,B)):raise ValueError('Matched sample clocks required')
            angle=max(abs(x['drive']['q'][mm.swivel_index]-y['drive']['q'][mm.swivel_index]) for x,y in zip(A,B))
            rate=max(abs(x['drive']['v'][mm.swivel_index]-y['drive']['v'][mm.swivel_index]) for x,y in zip(A,B))
            node=max(np.max(abs(np.asarray(x['drive']['q'][7:7+3*mm.cells])-y['drive']['q'][7:7+3*mm.cells])) for x,y in zip(A,B))
            result['comparison']=dict(angle_error_rad=angle,rate_error_rad_s=rate,node_error_m=node)
            result['passed']=bool(angle<=1e-5 and rate<=1e-3 and node<=1e-5)
    except Exception as error:result['failure']=repr(error)
    result['sources_unchanged']=before==initial.sources();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps({k:v for k,v in result.items() if k not in ('protocol','stability')}),flush=True)


if __name__=='__main__':main()

"""Existing adaptive solver with explicit decision-scale error units, not new physics."""
import argparse,hashlib,json,time
from pathlib import Path
from dataclasses import replace,asdict
from contextlib import contextmanager
import numpy as np
from scripts import artifact_json,n09_routed_checkpoint as legacy
from work import n09_swivel_loaded_probe as probe,n09_swivel_held_jacobian as tangent,n09_swivel_held_response as response
a=probe.a


def allocation(mm,active,tol):
    if not mm.swivel_mass or not 1e-11<=tol<=1e-6:raise ValueError('Owned yaw and explicit tolerance required')
    n=len(active);out=np.full(2*n+13,tol*.01);out[:n]=tol*.1;out[n:2*n]=tol*100
    out[n+list(active).index(mm.swivel_index)]=tol*10
    out[n+list(active).index(mm.guide_index)]=tol*1000
    return out


@contextmanager
def installed(mm,active):
    old=probe.stiff.solve_ivp;stats={}
    def solve(*args,**kwargs):
        if np.shape(args[2])!=(2*len(active)+13,) or not np.isscalar(kwargs['atol']):raise ValueError('Exact held-state layout required')
        values=allocation(mm,active,kwargs['rtol']);stats.update(actual_atol=values.tolist(),rtol=kwargs['rtol'])
        return old(*args,**{**kwargs,'atol':values})
    probe.stiff.solve_ivp=solve
    try:yield stats
    finally:probe.stiff.solve_ivp=old


def segmented_probe(m,e,s,fixed,tolerance,deadline,prefix_path):
    """Same 20 ms probe in 5 ms accepted intervals, one global energy origin."""
    mm=m.mechanical;v=np.array(s.drive.v);v[mm.swivel_index]=1.
    start=replace(s,drive=replace(s.drive,v=tuple(v)),modes=(2,0));state=start;energy=a.energy(m,e,start)
    began=time.perf_counter();rows=[];samples=[asdict(start)];failure=None;grid=np.arange(21)*.001;all_counts=[];units={}
    def diagnostic(d):
        _,_,_,contact=probe.guide.evaluate(mm,np.array(d.q),np.array(d.v),e.guide,e.order)
        return dict(energy_error_J=abs(a.energy(m,e,replace(state,drive=d))-energy),yaw_rad=d.q[mm.swivel_index],yaw_rate_rad_s=d.v[mm.swivel_index],
            guide_load_N=float(np.linalg.norm(contact['owner_reaction_N'])),penetration_m=contact['penetration_m'],person_speed_m_s=d.v[mm.size-7])
    try:
        while state.drive.time<.02-1e-12:
            if time.perf_counter()>deadline:raise RuntimeError('Output-units total review budget')
            now=state.drive.time;end=min(.02,now+.005)
            times=np.clip(grid[(grid>now+1e-12)&(grid<=end+1e-12)]-now,0.,end-now)
            with tangent.installed(m,e,state,fixed) as prepared,response.installed() as counts,installed(mm,prepared.active) as units:
                state,row=probe.stiff.advance(m,e,state,end-now,fixed=fixed,clutch_capacity=0.,brake_capacity=145.,isolated=True,tolerance=tolerance,
                    maximum_step=.001,mechanical_jacobian='finite',diagnostics=diagnostic,sample_times=times,on_sample=lambda x:samples.append(asdict(x)))
            all_counts.append(counts)
            rows.append(row)
            # Persist accepted physical work before any reporting calculation.
            prefix_path.write_text(artifact_json.dumps(dict(complete=False,scope='Accepted interval prefix, not a qualified case',tolerance=tolerance,
                initial_state=asdict(start),final_state=asdict(state),samples=samples,intervals=rows)),encoding='utf-8')
            print(dict(tolerance=tolerance,time_s=state.drive.time,calls=row['calls']),flush=True)
            if row['event']:raise RuntimeError('Explicit event continuation required: '+row['event'])
    except Exception as error:failure=repr(error)
    peaks={}
    for row in rows:
        for k,value in row['accepted_midpoint_diagnostic_peaks'].items():peaks[k]=max(peaks.get(k,0.),value)
    sample_error=max(abs(a.energy(m,e,a.restart.restore(legacy.native_template(start),artifact_json.normalize(r)))-energy) for r in samples)
    peaks['energy_error_J']=max(peaks.get('energy_error_J',0.),sample_error)
    complete=len(samples)==21 and max(abs(np.array([r['drive']['time'] for r in samples])-grid))<1e-12
    gate=1e-6+1e-5*max(1.,state.drive.environment_heat)
    return dict(tolerance=tolerance,method='Radau',completed=failure is None and complete,final_time_s=state.drive.time,failure=failure,initial_state=asdict(start),final_state=asdict(state),
        samples=samples,intervals=rows,peaks=peaks,energy_gate_J=gate,energy_passed=peaks['energy_error_J']<=gate,wall_s=time.perf_counter()-began,error_units=units,direct_response_counts=all_counts)


def run(input_path,output):
    if output.exists():raise ValueError('Fresh output-unit experiment required')
    output.mkdir(parents=True);began=time.perf_counter()
    def sources():return {**probe.initial.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,probe.__file__,tangent.__file__,response.__file__)}}
    before=sources();result=dict(passed=False,source_manifest=before,input_sha256=hashlib.sha256(input_path.read_bytes()).hexdigest(),scope=__doc__)
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        saved=json.loads(input_path.read_bytes());c,m,e,s,fixed,_=probe.initial.seed()
        if artifact_json.normalize(asdict(m.mechanical))!=saved['model']['mechanical'] or artifact_json.normalize(asdict(m.electrical))!=saved['model']['electrical']:raise ValueError('Original physical fixture required')
        e=a.restart.restore(legacy.native_template(e),saved['environment'])
        # Rebuild a new current initial state from the saved equilibrium, not
        # an obsolete restart envelope. Every old drive field must agree;
        # newly optional N10 fields retain their disabled defaults.
        d=saved['state']['drive'];drive=replace(s.drive,q=tuple(d['q']),v=tuple(d['v']),mode='brake',isolated=True)
        native=artifact_json.normalize(asdict(drive))
        if any(k not in native or native[k]!=value for k,value in d.items()):raise ValueError('Saved physical initial fields changed')
        if saved['state']['modes']!=[2,0]:raise ValueError('Original held modes required')
        s=replace(s,drive=drive,modes=(2,0))
        # Fresh current-RHS equilibrium check and cold preparation, no evolution.
        y,rhs,_=a.d.interval(m,s.drive,request=0.,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True)
        residual=max(abs(rhs(y)[rhs.coordinate_count:2*rhs.coordinate_count]));result['static_acceleration_max']=float(residual)
        if residual>1e-4:raise ValueError('Current equilibrium acceleration gate')
        result['preparation_s']=time.perf_counter()-began;cases=[];result['cases']=cases
        for tol in (1e-7,1e-8):
            row=segmented_probe(m,e,s,fixed,tol,began+420,output/('prefix-'+str(tol)+'.json'));cases.append(row)
            (output/('probe-'+str(tol)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
            print({k:row[k] for k in ('tolerance','completed','failure','wall_s','energy_passed')},flush=True)
            if not row['completed'] or not row['energy_passed'] or time.perf_counter()-began>420:break
        if len(cases)==2 and all(c['completed'] and c['energy_passed'] for c in cases):
            A,B=[c['samples'] for c in cases];mm=m.mechanical
            if len(A)!=len(B) or any(abs(x['drive']['time']-y['drive']['time'])>1e-12 for x,y in zip(A,B)):raise ValueError('Matching output clocks required')
            qerr=np.max(np.abs(np.array([x['drive']['q'] for x in A])-np.array([x['drive']['q'] for x in B])),axis=0)
            verr=np.max(np.abs(np.array([x['drive']['v'] for x in A])-np.array([x['drive']['v'] for x in B])),axis=0)
            spatial=np.r_[0:3,7:7+3*mm.cells,mm.size-8:mm.size-5]
            values=dict(spatial_position_m=float(max(qerr[spatial])),spatial_velocity_m_s=float(max(verr[spatial])),yaw_angle_rad=float(qerr[mm.swivel_index]),yaw_rate_rad_s=float(verr[mm.swivel_index]),guide_surface_speed_m_s=float(e.guide.outer_radius*verr[mm.guide_index]))
            limits=dict(spatial_position_m=1e-5,spatial_velocity_m_s=.005,yaw_angle_rad=1e-5,yaw_rate_rad_s=.001,guide_surface_speed_m_s=.005)
            result.update(comparison=values,limits=limits,passed=all(values[k]<=v for k,v in limits.items()))
    except Exception as error:result['failure']=repr(error)
    result.update(elapsed_s=time.perf_counter()-began,sources_unchanged=before==sources());result['passed'] &= result['sources_unchanged'] and result['elapsed_s']<=420
    # Full trajectories are retained separately, not duplicated in the summary.
    result['cases']=[{k:v for k,v in c.items() if k not in ('samples','intervals','initial_state','final_state')} for c in result.get('cases',[])]
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('source_manifest','cases')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args();raise SystemExit(0 if run(args.input,args.output)['passed'] else 1)

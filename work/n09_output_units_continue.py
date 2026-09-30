"""Fresh-process held-yaw restart and longer-motion check; no state reset.

Reuse unchanged physical RHS, output units, output/energy gates and 120 s
interval budgets. Restart 10--20 ms exactly, then extend both accepted
20 ms endpoints to 0.2 s. Overall review budget 1800 s including preparation.
This does not claim moving-material, spatial or slack qualification.
"""
import argparse,hashlib,json,time
from pathlib import Path
from dataclasses import asdict,replace
import numpy as np
from scripts import artifact_json,n09_routed_checkpoint as legacy
from work import n09_swivel_output_units_probe as base


def evolve(m,e,state,fixed,end,tol,origin_energy,deadline,output):
    rows=[];samples=[asdict(state)];failure=None;began=time.perf_counter()
    def diagnostic(d):
        meta=base.probe.guide.evaluate(m.mechanical,np.array(d.q),np.array(d.v),e.guide,e.order)[3]
        return dict(energy_error_J=abs(base.a.energy(m,e,replace(state,drive=d))-origin_energy),guide_load_N=float(np.linalg.norm(meta['owner_reaction_N'])))
    grid=np.arange(round(state.drive.time/.001),round(end/.001)+1)*.001
    try:
        while state.drive.time<end-1e-12:
            if time.perf_counter()>deadline:raise RuntimeError('Longer held-motion total review budget')
            now=state.drive.time;finish=min(end,now+(.005 if now<.02-1e-12 else .02))
            times=np.clip(grid[(grid>now+1e-12)&(grid<=finish+1e-12)]-now,0.,finish-now)
            with base.tangent.installed(m,e,state,fixed) as prepared,base.response.installed(),base.installed(m.mechanical,prepared.active):
                state,row=base.probe.stiff.advance(m,e,state,finish-now,fixed=fixed,clutch_capacity=0.,brake_capacity=145.,isolated=True,tolerance=tol,
                    maximum_step=.001,mechanical_jacobian='finite',diagnostics=diagnostic,sample_times=times,on_sample=lambda x:samples.append(asdict(x)))
            rows.append(row)
            output.write_text(artifact_json.dumps(dict(completed=False,initial_time_s=float(grid[0]),samples=samples,intervals=rows,final_state=asdict(state))),encoding='utf-8')
            print(dict(tolerance=tol,time_s=state.drive.time,calls=row['calls'],wall_s=time.perf_counter()-began),flush=True)
            if row['event']:raise RuntimeError('Explicit event continuation required: '+row['event'])
    except Exception as error:failure=repr(error)
    error=max([0.,*[r['accepted_midpoint_diagnostic_peaks']['energy_error_J'] for r in rows],*[abs(base.a.energy(m,e,base.a.restart.restore(legacy.native_template(state),x))-origin_energy) for x in artifact_json.normalize(samples)]])
    gate=1e-6+1e-5*max(1.,state.drive.environment_heat)
    complete=len(samples)==len(grid) and max(abs(np.array([s['drive']['time'] for s in samples])-grid))<1e-12
    result=dict(completed=failure is None and complete,energy_passed=error<=gate,energy_error_J=error,energy_gate_J=gate,failure=failure,samples=samples,intervals=rows,final_state=asdict(state),elapsed_s=time.perf_counter()-began)
    output.write_text(artifact_json.dumps(result),encoding='utf-8');return result


def run(initial,campaign,output):
    if output.exists():raise ValueError('Fresh continuation required')
    output.mkdir();began=time.perf_counter();saved=json.loads((campaign/'summary.json').read_bytes())
    sources={**saved['source_manifest'],__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    result=dict(scope=__doc__,passed=False,source_manifest=sources,initial_sha256=hashlib.sha256(initial.read_bytes()).hexdigest(),parent_sha256=hashlib.sha256((campaign/'summary.json').read_bytes()).hexdigest())
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        if not saved['passed'] or not saved['sources_unchanged'] or result['initial_sha256']!=saved['input_sha256']:raise ValueError('Original accepted campaign required')
        if any(hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h for p,h in sources.items()):raise ValueError('Changed source')
        fixture=json.loads(initial.read_bytes());_,m,e,s,fixed,_=base.probe.initial.seed()
        if artifact_json.normalize(asdict(m.mechanical))!=fixture['model']['mechanical']:raise ValueError('Matching mechanical model required')
        e=base.a.restart.restore(legacy.native_template(e),fixture['environment'])
        parents=[json.loads((campaign/('probe-'+str(t)+'.json')).read_bytes()) for t in (1e-7,1e-8)]
        template=legacy.native_template(s);origin=base.a.restart.restore(template,parents[0]['initial_state']);energy=base.a.energy(m,e,origin)
        # Cold preparation is charged to total budget, not an integration interval.
        state=base.a.restart.restore(template,parents[0]['samples'][10]);y,rhs,_=base.a.d.interval(m,state.drive,request=0.,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True);rhs(y)
        result['preparation_s']=time.perf_counter()-began
        restart=evolve(m,e,state,fixed,.02,1e-7,energy,began+1800,output/'restart.json')
        delta=np.array(restart['final_state']['drive']['q'])-parents[0]['final_state']['drive']['q']
        # Exact canonical equality covers all physical stores, modes and clocks.
        exact=artifact_json.normalize(restart['final_state'])==parents[0]['final_state']
        result['restart']=dict(passed=restart['completed'] and restart['energy_passed'] and exact,exact_state_equal=exact,max_q_error=float(max(abs(delta))))
        if not result['restart']['passed']:raise RuntimeError('Exact held-motion restart failed')
        cases=[]
        for tol,parent in zip((1e-7,1e-8),parents):
            state=base.a.restart.restore(template,parent['final_state'])
            row=evolve(m,e,state,fixed,.2,tol,energy,began+1800,output/('continue-'+str(tol)+'.json'));cases.append(row)
            if not row['completed'] or not row['energy_passed']:raise RuntimeError('Longer motion failed; accepted prefix retained')
        mm=m.mechanical;qa,qb=[np.array([s['drive']['q'] for s in r['samples']]) for r in cases];va,vb=[np.array([s['drive']['v'] for s in r['samples']]) for r in cases]
        if qa.shape!=qb.shape:raise ValueError('Same clocks required')
        spatial=np.r_[0:3,7:7+3*mm.cells,mm.size-8:mm.size-5]
        values=dict(spatial_position_m=float(np.max(abs(qa[:,spatial]-qb[:,spatial]))),spatial_velocity_m_s=float(np.max(abs(va[:,spatial]-vb[:,spatial]))),yaw_angle_rad=float(max(abs(qa[:,mm.swivel_index]-qb[:,mm.swivel_index]))),yaw_rate_rad_s=float(max(abs(va[:,mm.swivel_index]-vb[:,mm.swivel_index]))),guide_surface_speed_m_s=float(e.guide.outer_radius*max(abs(va[:,mm.guide_index]-vb[:,mm.guide_index]))))
        limits=saved['limits'];result.update(comparison=values,limits=limits,passed=all(values[k]<=v for k,v in limits.items()))
    except Exception as error:result['failure']=repr(error)
    result.update(elapsed_s=time.perf_counter()-began,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()))
    result['passed'] &= result['sources_unchanged'] and result['elapsed_s']<=1800
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k!='source_manifest'},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('initial',type=Path);p.add_argument('campaign',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args();raise SystemExit(0 if run(args.initial,args.campaign,args.output)['passed'] else 1)

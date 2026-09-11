"""Fixed-command replay: reference, fresh frozen Jacobian, and warm hint."""
import argparse,hashlib,json,sys,time
from dataclasses import replace
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import flux_interval_cached_candidate as cached,flux_continuation_contract as checkpoint,motor_hold_reference as fixture,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);paths=(Path(__file__),Path(cached.__file__),Path(fixture.__file__),Path('scripts/run_supported_flux_reference.py'),Path(artifact_json.__file__),a.input);sources={**checkpoint.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}};doc=json.loads(a.input.read_text());model=checkpoint.unpack(artifact_json.dumps(doc['checkpoint']))[0];m,s,_,inputs=fixture.initial();m=replace(m,gear=replace(m.gear,mesh_stiffness=1e5))
    if m!=model or len(doc['commands'])<101:raise ValueError('Exact reference model and 100 complete command intervals required')
    y=np.array(s.physical);size=14+6*m.mechanical.cells;y[size+3]=inputs['required_output_torque_Nm']/m.gear.mesh_stiffness;initial=replace(s,physical=tuple(y));energy=cached.h.accounted(m,initial);results=[]
    (a.output/'manifest.json').write_text(artifact_json.dumps(sources))
    for mode in ('reference','fresh','warm'):
        state=initial;cache=None;calls=0;maximum=0.;warm=0;began=time.perf_counter()
        for index,row in enumerate(doc['commands'][:100]):
            if abs(state.time-row['time'])>1e-15:raise ValueError('Exact command clock')
            duration=doc['commands'][index+1]['time']-row['time'];settings={k:v for k,v in row.items() if k!='time'}
            if mode=='reference':state,report=cached.reference.advance(m,state,duration,**settings)
            else:state,report,cache=cached.advance(m,state,duration,cache=cache if mode=='warm' else None,**settings);warm+=int(report['cache_used'])
            calls+=sum(report['phase_calls'].values());maximum=max(maximum,abs(cached.h.accounted(m,state)-energy))
        result=dict(mode=mode,physical=list(state.physical),numerical_defect=state.numerical_defect,projection_work=state.projection_work,time=state.time,calls=calls,warm_intervals=warm,max_energy_error=maximum,elapsed_s=time.perf_counter()-began);results.append(result);(a.output/f'{mode}.json').write_text(artifact_json.dumps(result));print({k:v for k,v in result.items() if k!='physical'},flush=True)
    error=max(float(np.max(abs(np.asarray(r['physical'])-results[0]['physical']))) for r in results[1:]);defect=max(abs(r['numerical_defect']-results[0]['numerical_defect']) for r in results[1:]);ratio=results[2]['calls']/results[0]['calls'];checks=dict(physical_parity=error<1e-7,defect_parity=defect<1e-8,energy=max(r['max_energy_error'] for r in results)<1e-6,fewer_evaluations=ratio<.9,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()));report=dict(passed=all(checks.values()),checks=checks,physical_error=error,numerical_defect_error=defect,evaluation_ratio=ratio,results=results,source_manifest=sources,scope='100 fixed-command intervals only; unchanged residual equations. Timings are diagnostic under concurrent work, not clean hardware benchmarks. No full control/event/restart adoption.')
    (a.output/'summary.json').write_text(artifact_json.dumps(report));print({k:v for k,v in report.items() if k not in ('results','source_manifest')});raise SystemExit(0 if report['passed'] else 1)

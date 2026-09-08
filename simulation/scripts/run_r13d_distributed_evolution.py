"""Closed free-span mesh and timestep campaign; retains failed physical gates."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_storage_chain as m
from simulation.src.odm_sim.stage12a3_joined_cable import sources
from simulation.tests.test_r13_storage_chain import fixture


def run(cells,dt):
    model,state=fixture(); model,state=m.refine_spans(model,state,cells)
    initial=m.evaluate(model,state); start=time.perf_counter(); trace=[]; failure=None
    for i in range(round(.002/dt)+1):
        row=m.evaluate(model,state)
        trace.append({'time':state.time,'energy_error':row['energy']-state.work-state.constraint_work-initial['energy'],
                      'constraint_gap':row['constraint_gap'],'momentum_error':[float(np.linalg.norm(a-b)) for a,b in zip(initial['momenta'],row['momenta'])],
                      'minimum_normal':row['minimum_normal_per_length']})
        if i==round(.002/dt): break
        try: state=m.step(model,state,dt)
        except Exception as exc:
            failure={'type':type(exc).__name__,'reason':str(exc),'last_returned_time':state.time}; break
    q=np.array(state.q); v=np.array(state.v)
    field=[]
    for func in (m.feed_point,m.active_point):
        field.append([(func(model,q,float(u))[2]@v).tolist() for u in np.linspace(0,1,65)])
    return {'cells':cells,'dt':dt,'elapsed_s':time.perf_counter()-start,'failure':failure,'q':state.q,'v':state.v,'field_velocity':field,'trace':trace}


if __name__=='__main__':
    out=ROOT/'results/r13d-distributed-evolution'; out.mkdir(parents=True,exist_ok=True)
    before=sources(); script_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(); rows=[]
    for cells,dt in ((2,5e-5),(4,5e-5),(8,5e-5),(8,2.5e-5)):
        row=run(cells,dt); rows.append(row)
        (out/'partial.json').write_text(json.dumps({'rows':rows,'sources':before,'script_hash':script_hash},indent=2)+'\n',encoding='utf-8')
        print(json.dumps({k:row[k] for k in ('cells','dt','elapsed_s','failure')}),flush=True)
    differences=[float(np.sqrt(np.mean((np.array(a['field_velocity'])-b['field_velocity'])**2))) for a,b in zip(rows,rows[1:])]
    complete=all(r['failure'] is None for r in rows)
    gates={'complete':complete,'energy_under_1e_7_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-7,
           'constraint_gap_under_1e_7_m':max(t['constraint_gap'] for r in rows for t in r['trace'])<1e-7,
           'momentum_under_1e_7':max(max(t['momentum_error']) for r in rows for t in r['trace'])<1e-7,
           'mesh_difference_decreases':complete and differences[1]<differences[0],
           'time_error_below_mesh_error':complete and differences[2]<.1*differences[1],
           'sources_unchanged':before==sources()}
    report={'checkpoint':'R13.d evolving distributed mesh','R13_complete':False,'passed':all(gates.values()),'gates':gates,'field_velocity_rms_changes':differences,
            'rows':rows,'sources':before,'script_hash':script_hash,'scope':'Soft-material 2 ms unforced reference; not realistic 120 kg supported use or settled peak-load convergence.'}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('passed','gates','field_velocity_rms_changes')}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)

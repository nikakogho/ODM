"""Short continuous onset/release campaign for joined passive pad boundaries."""
from dataclasses import replace,asdict
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_switched_material as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_support_boundary import fixture
from simulation.scripts.run_regression import manifest
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def run(name,model,start,controls,dt):
    state=start; initial=m.accounted(model,state); trace=[]; resumed=None; failure=None
    steps=round(1e-4/dt); begin=time.perf_counter()
    for i in range(steps+1):
        row=m.evaluate(model,state,controls); pad=row['boundary']['pads'][0]
        trace.append({'time':state.material.time,'pad_normal':pad['normal_load'],'pad_penetration':pad['penetration'],
                      'endpoint_force':row['boundary']['receiver']['force'],'boundary_heat':state.boundary_heat,
                      'energy_error':m.accounted(model,state)-initial,'constraint_residual':row['constraint_residual']})
        if i==steps//2: resumed=m.restore(model,json.loads(dumps(m.snapshot(model,state))))
        if i==steps: break
        try: state=m.step(model,state,dt,controls)
        except Exception as exc: failure={'type':type(exc).__name__,'reason':str(exc)}; break
    exact=False
    if failure is None:
        for _ in range(steps-steps//2): resumed=m.step(model,resumed,dt,controls)
        exact=resumed==state
    return {'name':name,'dt':dt,'trace':trace,'final':m.base.packed(state),'failure':failure,'restart_exact':exact,'elapsed_s':time.perf_counter()-begin}

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--compensate-battery',action='store_true'); args=parser.parse_args()
    out=args.output
    if out.exists(): raise SystemExit('Refusing to overwrite support evidence')
    out.mkdir(parents=True); before=manifest(); cases=[]; controls=m.topology.Controls(duty=.1)
    for name,sign in (('onset',1.),('release',-1.)):
        model,state=fixture(); model=replace(model,compensate_battery_updates=args.compensate_battery); pad=model.pads[0]
        point=np.array(state.lower.position)+np.array(pad.local_point)
        model=replace(model,pads=(replace(pad,plane_offset=float(np.dot(pad.normal,point)-sign*1e-6)),))
        v=np.array(state.material.v)
        for k in (0,3,6): v[k+2]+=sign*.02
        state=replace(state,material=replace(state.material,v=tuple(map(float,v))),
                      lower=replace(state.lower,velocity=(0.,0.,sign*.02)))
        cases.append((name,model,state))
    inputs={'cases':[{'name':name,'model':asdict(model),'initial':asdict(state)} for name,model,state in cases],
            'controls':asdict(controls),'source_manifest':before,'physics_sources':m.sources(),
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/'inputs.json').write_text(dumps(inputs),encoding='utf-8'); rows=[]
    for name,model,state in cases:
        for dt in (2e-6,1e-6,.5e-6):
            row=run(name,model,state,controls,dt); rows.append(row)
            (out/'partial.json').write_text(dumps({'rows':rows}),encoding='utf-8')
            print(dumps({key:row[key] for key in ('name','dt','failure','restart_exact','elapsed_s')}),flush=True)
    differences=[float(np.max(abs(rows[i]['final']-rows[i+1]['final']))) for i in (0,1,3,4)]
    gates={'complete':all(r['failure'] is None for r in rows),'restart_exact':all(r['restart_exact'] for r in rows),
           'energy_under_1e_8_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
           'force_constraints_under_1e_8':max(t['constraint_residual'] for r in rows for t in r['trace'])<1e-8,
           'refinement_under_1e_8':max(differences)<1e-8,
           'onset_and_release_observed':all(r['trace'][0]['pad_normal']==0 and r['trace'][-1]['pad_normal']>0 for r in rows[:3]) and all(r['trace'][0]['pad_normal']>0 and r['trace'][-1]['pad_normal']==0 for r in rows[3:]),
           'physical_heat_nonnegative':all(t['boundary_heat']>=0 for r in rows for t in r['trace']),
           'inputs_unchanged':before==manifest()}
    report={'passed':all(gates.values()),'R13_complete':False,'gates':gates,'rows':rows,'coarse_fine_differences':differences,
            'inputs_sha256':hashlib.sha256((out/'inputs.json').read_bytes()).hexdigest(),
            'scope':'0.1 ms soft-cable passive-pad onset/release; not realistic supported equilibrium or capture/retention validation.'}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
    fig,axes=plt.subplots(1,3,figsize=(14,4),layout='constrained')
    for r in rows:
        if r['dt']!=.5e-6: continue
        trace=r['trace']; t=[x['time']*1e6 for x in trace]
        for ax,key,scale in zip(axes,('pad_normal','boundary_heat','energy_error'),(1.,1.,1.)):
            ax.plot(t,[x[key]*scale for x in trace],label=r['name']); ax.legend(); ax.grid(alpha=.25); ax.set_xlabel('Time (microseconds)')
    for ax,label in zip(axes,('Pad normal force (N)','Boundary damping heat (J)','Energy balance error (J)')): ax.set_ylabel(label)
    fig.suptitle('Joined passive support: contact onset and release, not a balanced-person demonstration')
    fig.savefig(out/'contact-crossing.png',dpi=150)
    print(dumps(gates)); raise SystemExit(0 if report['passed'] else 1)

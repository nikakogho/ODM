"""Reserve-stop trajectory refinement and explicit invalid full-impact case."""
from dataclasses import replace,asdict,fields
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_finite_inventory as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_finite_inventory import fixture
from simulation.tests.test_r13_material_thermal import compiled_fixture
from simulation.tests.test_r13_inventory_contact import fixture as moving_fixture
from simulation.scripts.run_regression import manifest
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def run(name,model,start,dt):
    state=start; energy=m.accounted(model,state); steps=round(1e-5/dt); trace=[]; resumed=None
    for i in range(steps+1):
        trace.append({'time':state.material.time,'stored_length':state.material.q[16],'stored_rate':state.material.v[15],
                      'energy_error':m.accounted(model,state)-energy,'mode':state.inventory_mode,'loss':state.inventory_loss,'numerical_work':state.inventory_numerical_work})
        if i==steps//2: resumed=m.restore(model,json.loads(dumps(m.snapshot(model,state))))
        if i==steps: break
        state=m.step(model,state,dt,event_tolerance=1e-12)
    for _ in range(steps-steps//2): resumed=m.step(model,resumed,dt,event_tolerance=1e-12)
    return {'name':name,'dt':dt,'trace':trace,'final':m.base.base.packed(state),'events':state.inventory_events,'restart_exact':resumed==state}

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args(); out=args.output
    if out.exists(): raise SystemExit('Refusing to overwrite finite inventory evidence')
    out.mkdir(parents=True); before=manifest(); cases=[]
    for name,e in (('empty_hold',0.),('empty_rebound',.3)):
        model,state=fixture(e); cases.append((name,replace(model,compensate_battery_updates=True),state))
    model,state=compiled_fixture(); state=m.State(**{x.name:getattr(state,x.name) for x in fields(state)})
    w=state.material.q[16]; model=replace(model,inventory_limits=m.limits.Limits(w-.01,w),compensate_battery_updates=True)
    cases.append(('full_release',model,replace(state,inventory_mode='full')))
    failed_model,failed_state=moving_fixture(.1); failed_state=m.State(**{x.name:getattr(failed_state,x.name) for x in fields(failed_state)})
    w=failed_state.material.q[16]; failed_model=replace(failed_model,inventory_limits=m.limits.Limits(w-.01,w+1e-7))
    inputs={'cases':[{'name':name,'model':asdict(model),'initial_state':asdict(state)} for name,model,state in cases],
            'abrupt_full_case':{'model':asdict(failed_model),'initial_state':asdict(failed_state)},'source_manifest':before,
            'physics_sources':m.sources(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/'inputs.json').write_text(dumps(inputs),encoding='utf-8'); rows=[]
    for name,model,state in cases:
        for dt in (2e-6,1e-6,.5e-6):
            row=run(name,model,state,dt); rows.append(row)
            (out/'partial.json').write_text(dumps({'rows':rows}),encoding='utf-8')
            print(dumps({'name':name,'dt':dt,'restart_exact':row['restart_exact']}),flush=True)
    full_failure=None
    try: m.step(failed_model,failed_state,2e-6,event_tolerance=1e-12)
    except m.EnergyError as exc: full_failure=str(exc)
    differences=[float(np.max(abs(rows[i]['final']-rows[i+1]['final']))) for i in (0,1,3,4,6,7)]
    gates={'exact_restarts':all(r['restart_exact'] for r in rows),
           'energy_under_1e_8_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
           'state_refinement_under_1e_7':max(differences)<1e-7,
           'root_work_under_1e_8_J':max(abs(t['numerical_work']) for r in rows for t in r['trace'])<1e-8,
           'intended_modes':all(r['trace'][-1]['mode']==('empty' if r['name']=='empty_hold' else 'free') for r in rows),
           'abrupt_full_invalidity_exposed':full_failure=='no passive retained-guide inventory impulse','inputs_unchanged':before==manifest()}
    report={'bounded_campaign_passed':all(gates.values()),'full_inventory_integration_complete':False,'R13_complete':False,'gates':gates,
            'rows':rows,'refinement_differences':differences,'abrupt_full_failure':full_failure,
            'inputs_sha256':hashlib.sha256((out/'inputs.json').read_bytes()).hexdigest(),
            'scope':'Empty reserve stop/hold/rebound and initial full-hold release; abrupt full-stop retained contact is unsupported, not a successful stop.'}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
    fig,axes=plt.subplots(1,3,figsize=(14,4),layout='constrained')
    for row in rows:
        if row['dt']!=.5e-6: continue
        trace=row['trace']; t=[x['time']*1e6 for x in trace]
        axes[0].plot(t,[(x['stored_length']-trace[0]['stored_length'])*1e6 for x in trace],label=row['name'])
        axes[1].plot(t,[x['stored_rate'] for x in trace],label=row['name'])
        axes[2].plot(t,[x['energy_error'] for x in trace],label=row['name'])
    for ax,label in zip(axes,('Inventory change (micrometers reference length)','Inventory rate (m/s)','Energy balance residual (J)')):
        ax.set(xlabel='Time (microseconds)',ylabel=label); ax.grid(alpha=.25); ax.legend(fontsize=8)
    fig.suptitle('Finite reserve boundary events — abrupt full-stop case remains rejected')
    fig.savefig(out/'reserve-events.png',dpi=150)
    print(dumps(gates)); raise SystemExit(0 if report['bounded_campaign_passed'] else 1)

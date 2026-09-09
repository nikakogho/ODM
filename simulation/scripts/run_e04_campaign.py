"""Bounded supported-motion campaign; capture true 3D poses and failures."""
import argparse
from copy import deepcopy
import json
import math
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import e02_engineering_inputs as inputs
from simulation.src.odm_sim import e04_split_drive as model
from simulation.scripts.run_regression import manifest

def summary_json(summary):
    """Legacy extrema have infinite sentinels when their phase never occurs."""
    missing=[k for k,v in summary.items() if isinstance(v,float) and not math.isfinite(v)]
    return {k:None if k in missing else v for k,v in summary.items()},missing


def frame(w):
    f=inputs.p.progress_row(w)
    k=inputs.p.body._kinematics(w.base.i21.a5b.body,w.state.body_state_26)
    lines=w.physics.line_states(w.s,w.state)
    f.update(lower_com_m=k['pl'],upper_com_m=k['pu'],
        lines={s:dict(eye_m=lines[s]['fairlead'],anchor_m=w.state.projectiles[s].p,
                      tension_n=lines[s]['tension'],paid_m=w.state.projectiles[s].paid_length_m,
                      stored_m=w.base.i21.a5b.total_cable_length_m-w.state.projectiles[s].paid_length_m,
                      output_rad_s=w.state.axes[s].omega_rad_per_s,motor_rad_s=w.split_rotors[s]['omega'],
                      phase_current_a=w.state.axes[s].phase_current_a,clutch_locked=w.state.axes[s].clutch_locked,
                      applied_brake_nm=w.axis_diag.get(s,{}).get('brake_torque'))
               for s in inputs.p.SIDES})
    return f


def specs(stage,config):
    rows=[('nominal',deepcopy(config),'none',None)]
    if stage=='E04':
        rows.extend((name,deepcopy(config),fault,.0 if name=='hold-power-loss' else 2.5) for name,fault in
                    [('hold-power-loss','dual_drive_power_loss'),('moving-power-loss','dual_drive_power_loss'),('remote-loss','remote_heartbeat_loss'),('left-clutch-open','left_clutch_open')])
        c=deepcopy(config); c['geometry']['right_eye_lower_local_m'][1]+=.02
        rows.append(('asymmetric-eye',c,'none',None))
    elif stage=='E05':
        for name,section,key,value in [('90kg-person','person','mass_kg',90.),('20kg-equipment','equipment','mass_kg',20.),
            ('soft-line','cable','ea_n',1250000.),('low-friction','drive','capstan_mu',.08),('weak-brake','drive','brake_input_torque_n_m',2.)]:
            c=deepcopy(config); c[section][key]=value
            rows.append((name,c,'dual_drive_power_loss' if name in ('low-friction','weak-brake') else 'none',2.5 if name in ('low-friction','weak-brake') else None))
        rows.append(('slow-local-brake',deepcopy(config),'left_clutch_open',2.5))
    elif stage=='E06':
        rows.extend((name,deepcopy(config),fault,2.5) for name,fault in [('moving-power-loss','dual_drive_power_loss'),('left-clutch-open','left_clutch_open')])
        c=deepcopy(config); c['geometry']['right_eye_lower_local_m'][1]+=.02; rows.append(('asymmetric-eye',c,'none',None))
    return rows


def run_case(d,x,eyes,c,name,fault,fault_time,dt,world_class=model.SplitWorld):
    start=time.perf_counter(); row=dict(name=name,inputs=c,fault_requested=fault,fault_time_s=fault_time,dt_s=dt,failure=None,frames=[],execution_completed=False)
    try:
        dynamic,state,fit,report=inputs.prepare(d,x,eyes,c); row['initialization']=report
        if not report['ready']: raise ValueError('Initial equilibrium failed')
        case=inputs.p.ascent.Case(name,'none' if fault=='left_clutch_open' else fault,fault_time)
        brake_apply_s=.1 if name=='slow-local-brake' else .03
        w=world_class(dynamic,case,state,fit,dt_s=dt,brake_apply_s=brake_apply_s)
        row['local_disconnect_brake_apply_s']=brake_apply_s
        row['load_side_equivalent_inertia_kg_m2']=w.split_load_inertia
        row['load_side_brake_capacity_nm']=dynamic.i22b.i21.a5b.drive.brake_output_torque_n_m
        row['frames'].append(frame(w)); injected=False
        while not w.finished:
            if time.perf_counter()-start>600: raise TimeoutError('10 minute case budget')
            if fault=='left_clutch_open' and not injected and w.index*w.dt>=fault_time:
                axis=w.state.axes['left']; axis.clutch_locked=False; axis.fault_code='LEFT_CLUTCH_OPEN'; injected=True
            ticks=min(w.output_stride,w.steps-w.index+1)
            if fault=='left_clutch_open' and not injected: ticks=min(ticks,max(1,round(fault_time/w.dt)-w.index))
            w.advance(ticks); row['frames'].append(frame(w))
        result=w.result(); summary,missing=summary_json(result.summary)
        row.update(summary=summary,unobserved_summary_fields=missing,energy=w.energy,samples=result.samples,execution_completed=True)
        row['numerical_gates']={k:0<=w.energy[k]<=v for k,v in [('maximum_body_residual_j',.001),('maximum_rotor_residual_j',1e-8),('maximum_interface_mismatch_j',.02)]}
        row['passed_numerical_gates']=all(row['numerical_gates'].values())
    except Exception as ex:
        row['failure']=type(ex).__name__+': '+str(ex)
        if 'w' in locals(): row.update(last_tick=w.index,energy=w.energy,last_phase=w.phase)
    row['elapsed_s']=time.perf_counter()-start
    return row


def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); p.add_argument('--stage',choices=['E04','E05','E06'],default='E04'); p.add_argument('--config',type=Path,default=ROOT/'simulation/scenarios/e02_supported_reference.json'); p.add_argument('--dt',type=float,default=.0005); p.add_argument('--only',nargs='+')
    a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    before=manifest(); raw=a.config.read_bytes(); config=inputs.validate(json.loads(raw)); start=time.perf_counter()
    d,x,eyes,_=inputs.p.prepare_reference(inputs.p.load_inputs(inputs.p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))
    if a.only and (set(a.only)-{r[0] for r in specs(a.stage,config)}): p.error('Unknown case selection')
    a.output.mkdir(parents=True); rows=[]
    for name,c,fault,at in specs(a.stage,config):
        if a.only and name not in a.only: continue
        print('Run '+name,flush=True)
        row=run_case(d,x,eyes,c,name,fault,at,a.dt); rows.append(row)
        (a.output/(name+'.json')).write_text(json.dumps(row,indent=2,allow_nan=False))
        print(json.dumps({k:v for k,v in row.items() if k not in ('inputs','frames','samples','initialization','summary','energy')}),flush=True)
    report=dict(stage=a.stage,rows=[{k:v for k,v in r.items() if k not in ('frames','samples')} for r in rows],source_manifest=before,sources_unchanged=before==manifest(),inputs_unchanged=raw==a.config.read_bytes(),elapsed_s=time.perf_counter()-start,hardware_predictive=False,
        scope='Supported reduced model only; no launch join, reengagement, end-stop impact, electrical fault transient, or harness pressure')
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    return 0 if report['sources_unchanged'] and report['inputs_unchanged'] and all(r['execution_completed'] for r in rows) else 1

if __name__=='__main__': raise SystemExit(main())

"""Reproducible energy-port campaign, with an optional full-regression seal."""
from datetime import datetime, timezone
import argparse
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import stage12a2_energy_ports as m


def write(path,value): path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def combined_residual(world,initial):
    """Independent whole-mechanical balance, sampled at report boundaries.

    No interface-error correction is added to force this account to close.
    """
    e=world.energy; drive=world.base.i21.a5b.drive
    delta_rotor=sum(.5*drive.output_inertia_kg_m2*(world.state.axes[s].omega_rad_per_s**2-initial.axes[s].omega_rad_per_s**2) for s in m.prior.SIDES)
    return (world.initial_energy+world.external_work+world.constraint_work+e['material_flux_j']+e['motor_work_j']+e['tail_work_j']-e['motor_friction_j']-e['gearbox_loss_j']-e['brake_work_j']-world.internal_damping_loss-world.physics.mechanical_energy(world.base,world.state)-delta_rotor)


def campaign(config):
    p=m.prior; sources=m.source_manifest()
    if config.get('schema_version')!=1 or config.get('checkpoint')!='12A-2': raise ValueError('requires Stage 12A-2 schema 1')
    if any(config.get(k) is not False for k in ('hardware_predictive','motion_authorized','support_release_authorized')): raise ValueError('simulation-only flags required')
    if (config.get('maximum_person_mass_kg'),config.get('carried_system_mass_kg'))!=(120,40): raise ValueError('this campaign covers the 160 kg reference')
    for key,value in config['acceptance_gates'].items(): m.finite(value,key,nonnegative=True)
    checkpoint=json.loads((ROOT/config['reference_checkpoint']).read_text())
    if checkpoint['integrity_sha256']!=p.integrity(checkpoint) or checkpoint['status']!='STAGE_12A1_SHARED_TIMELINE_REFERENCE_PASSED' or not all(checkpoint['acceptance'].values()): raise ValueError('invalid 12A-1 checkpoint')
    # Old checkpoints bind only the files present when sealed; new modules do
    # not invalidate old results, but changed old files do.
    for path,sha in checkpoint['source_manifest'].items():
        if p.sha(ROOT/path)!=sha: raise ValueError('changed reference source: '+path)
    for path,sha in checkpoint['artifacts'].items():
        if p.sha((ROOT/config['reference_checkpoint']).parent/path)!=sha: raise ValueError('changed reference artifact: '+path)
    inputs=p.load_inputs(ROOT/config['reference_scenario'])
    d,x,e,_=p.prepare_reference(inputs)
    nominal=next(c for c in d.cases if c.name=='nominal_short_supported_ascent')
    rows=[]; traces={}; worlds={}
    cases=[('nominal',nominal),('dual_drive_power_loss',p.ascent.Case(name='energy_power_loss',fault='dual_drive_power_loss',fault_time_s=config['fault_time_s']))]
    for label,case in cases:
        for dt in config['physics_dt_s']:
            print(f'run {label} dt={dt}',flush=True)
            w=m.EnergyWorld(d,case,x,e,dt_s=dt); trace=[]
            while not w.finished:
                w.advance(min(w.output_stride,w.steps-w.index+1))
                trace.append({'time_s':w.index*w.dt,'rise_m':p.body._kinematics(w.base.i21.a5b.body,w.state.body_state_26)['com'][1]-w.initial_com[1],'combined_signed_residual_j':combined_residual(w,x),**w.energy})
            r=w.result(); key=f'{label}_{dt}'
            rows.append({'name':label,'dt_s':dt,'summary':r.summary,'energy':w.energy,'maximum_sampled_combined_residual_j':max(abs(t['combined_signed_residual_j']) for t in trace)})
            traces[key]=trace; worlds[key]=w
    for kind in ('remote_heartbeat_loss','right_encoder_stuck'):
        print('run '+kind,flush=True)
        w=m.EnergyWorld(d,p.ascent.Case(name='energy_'+kind,fault=kind,fault_time_s=config['fault_time_s']),x,e)
        r=w.run(); rows.append({'name':kind,'dt_s':w.dt,'summary':r.summary,'energy':w.energy,'terminal_combined_residual_j':combined_residual(w,x)})
    print('verify old off-switch and JSON controller/event boundaries',flush=True)
    old=m.EnergyWorld(d,nominal,x,e,mode='legacy').run()
    saved=json.loads(inputs.stage11b_scenario.dependency_paths['stage10b_motion_history'].read_text())
    off=p.compare(saved,old.samples)
    chain=m.EnergyWorld(d,nominal,x,e); restart=[]
    for tick in config['restart_ticks']:
        if tick>chain.index: chain.advance(tick-chain.index)
        doc=json.loads(json.dumps(chain.snapshot(),allow_nan=False))
        chain=m.EnergyWorld.restore(d,nominal,e,doc)
        restart.append({'tick':tick,'exact':chain.snapshot()==doc})
    chain_result=chain.run(); reference=worlds[f'nominal_{config["accepted_maximum_dt_s"]}']
    restart_exact=chain_result.samples==reference.result().samples and chain_result.events==reference.result().events and chain_result.summary==reference.result().summary and chain.energy==reference.energy
    # A separate restart after the fault has latched tests evolving brake memory.
    fault_case=cases[1][1]; f=m.EnergyWorld(d,fault_case,x,e); f.advance(round(2.521/f.dt))
    f=m.EnergyWorld.restore(d,fault_case,e,json.loads(json.dumps(f.snapshot(),allow_nan=False)))
    fault_result=f.run(); fault_reference=worlds[f'dual_drive_power_loss_{config["accepted_maximum_dt_s"]}']
    fault_exact=fault_result.samples==fault_reference.result().samples and fault_result.summary==fault_reference.result().summary and f.energy==fault_reference.energy
    gates=config['acceptance_gates']; accepted=[r for r in rows if r['dt_s']<=config['accepted_maximum_dt_s']]
    acceptance={
        'legacy_21040_numbers_exact':off['exact'] and off['numeric_values_compared']==21040,
        'controller_boundary_restarts_exact':all(r['exact'] for r in restart) and restart_exact,
        'brake_transient_restart_exact':fault_exact,
        'all_nominal_runs_complete':all(r['summary']['completed'] for r in rows if r['name']=='nominal'),
        'all_faults_reach_braked_hold':all(r['summary']['holding_brakes_applied_at_terminal'] and r['summary']['terminal_state']=='I2_2C_FAULT_BRAKE_HELD' for r in rows if r['name']!='nominal'),
        'no_support_release':all(r['summary']['support_release_occurred'] is False for r in rows),
        'no_clutch_disconnection':all(r['summary']['clutch_unlock_occurred'] is False for r in rows),
        'passive_losses':all(all(r['energy'][k]>=-1e-10 for k in ('brake_work_j','gearbox_loss_j','motor_friction_j')) for r in rows),
        'sampled_combined_energy_balance':all((r['maximum_sampled_combined_residual_j'] if 'maximum_sampled_combined_residual_j' in r else abs(r['terminal_combined_residual_j']))<=gates['maximum_interface_work_mismatch_j']+gates['maximum_body_energy_residual_j'] for r in accepted),
        'accepted_resolution_is_exercised':len(accepted)==6 and reference.dt==config['accepted_maximum_dt_s'] and config['accepted_maximum_dt_s']==.0005,
        'coarse_fault_rejection_preserved':worlds['dual_drive_power_loss_0.001'].energy['maximum_interface_mismatch_j']>gates['maximum_interface_work_mismatch_j'],
    }
    for key,limit in [('maximum_body_residual_j','maximum_body_energy_residual_j'),('maximum_rotor_residual_j','maximum_rotor_energy_residual_j'),('maximum_interface_mismatch_j','maximum_interface_work_mismatch_j')]:
        acceptance[key]=all(r['energy'][key]<=gates[limit] for r in accepted)
    for key in ('maximum_thermal_energy_residual_j','maximum_electrical_power_residual_w'):
        acceptance[key]=all(r['summary'][key]<=gates[key] for r in rows)
    acceptance['nominal_motion_bounds']=all(r['summary']['final_rise_error_m']<=gates['maximum_nominal_final_rise_error_m'] and r['summary']['maximum_height_overshoot_m']<=gates['maximum_nominal_height_overshoot_m'] for r in rows if r['name']=='nominal')
    refinement=[]
    for name,_ in cases:
        selected=[r for r in rows if r['name']==name]
        for a,b in zip(selected,selected[1:]):
            refinement.append({'name':name,'coarse_dt_s':a['dt_s'],'fine_dt_s':b['dt_s'],'interface_error_ratio':b['energy']['maximum_interface_mismatch_j']/a['energy']['maximum_interface_mismatch_j'],'final_position_difference_m':p.body.norm(p.body.sub(a['summary']['final_com_m'],b['summary']['final_com_m'])),'peak_tension_difference_n':abs(a['summary']['maximum_tension_n']-b['summary']['maximum_tension_n'])})
    acceptance['interface_error_refines']=all(r['interface_error_ratio']<=gates['maximum_interface_refinement_ratio'] for r in refinement)
    acceptance['trajectory_refines']=all(r['final_position_difference_m']<=gates['maximum_final_position_refinement_difference_m'] and r['peak_tension_difference_n']<=gates['maximum_peak_tension_refinement_difference_n'] for r in refinement)
    acceptance['unchanged_sources']=sources==m.source_manifest()
    for row in rows:
        row['accepted_resolution']=row['dt_s']<=config['accepted_maximum_dt_s']
        row['interface_gate_passed']=row['energy']['maximum_interface_mismatch_j']<=gates['maximum_interface_work_mismatch_j']
    return {'acceptance':acceptance,'accepted_maximum_dt_s':config['accepted_maximum_dt_s'],'runs':rows,'refinement':refinement,'off_switch':off,'restarts':restart,'sources':sources,'reference_checkpoint_sha256':p.sha(ROOT/config['reference_checkpoint'])},traces


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--seal',action='store_true'); args=ap.parse_args()
    config_path=ROOT/'scenarios/stage_12a2_energy_ports.json'; config=json.loads(config_path.read_text())
    out=ROOT/'results/stage_12a2/energy_ports'; out.mkdir(parents=True,exist_ok=True)
    cp_path=out/'stage_12a2_checkpoint.json'; started=time.perf_counter()
    audit,traces=campaign(config)
    if not all(audit['acceptance'].values()):
        write(out/'failed_audit.json',audit); cp_path.unlink(missing_ok=True)
        print(json.dumps(audit['acceptance'],indent=2)); return 1
    if args.seal:
        if json.loads((out/'summary.json').read_text())['audit']!=audit or json.loads((out/'energy_time_history.json').read_text())!=traces: raise ValueError('fresh campaign differs')
        regression_path=out.parent/'verification/regression.json'; regression=json.loads(regression_path.read_text())
        if not regression['passed'] or any(regression[k] for k in ('failures','errors','skipped','expected_failures','unexpected_successes','sources_changed_during_run')): raise ValueError('clean complete regression required')
        for path,sha in regression['source_manifest'].items():
            if m.prior.sha(ROOT/path)!=sha: raise ValueError('stale regression: '+path)
        if 'tests/test_stage12a2_energy_ports.py' not in {path.replace('\\','/') for path in regression['source_manifest']}: raise ValueError('missing new tests')
        cp={'schema_version':1,'status':'STAGE_12A2_REDUCED_ENERGY_PORTS_PASSED','hardware_predictive':False,'motion_authorized':False,'support_release_authorized':False,'continuous_launch_to_stop':False,'physical_stop_proven':False,'acceptance':audit['acceptance'],'source_manifest':audit['sources'],'scenario_sha256':m.prior.sha(config_path),'reference_checkpoint_sha256':audit['reference_checkpoint_sha256'],'regression_sha256':m.prior.sha(regression_path),'artifacts':{name:m.prior.sha(out/name) for name in ('summary.json','energy_time_history.json')},'verification_scripts':{name:m.prior.sha(ROOT/'scripts'/name) for name in ('run_stage_12a2.py','extract_stage12a2_ports.py','run_parallel_regression.py','run_regression.py')},'not_modeled':config['not_modeled']}
        cp['integrity_sha256']=m.prior.integrity(cp); write(cp_path,cp)
    else:
        cp_path.unlink(missing_ok=True); write(out/'summary.json',{'generated_utc':datetime.now(timezone.utc).isoformat(),'elapsed_s':time.perf_counter()-started,'audit':audit}); write(out/'energy_time_history.json',traces)
    print(json.dumps({'gates':len(audit['acceptance']),'passed':sum(audit['acceptance'].values()),'sealed':args.seal,'elapsed_s':time.perf_counter()-started})); return 0


if __name__=='__main__': raise SystemExit(main())

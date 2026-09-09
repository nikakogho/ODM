"""Export editable inputs or run bounded supported-model input checks."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import e02_engineering_inputs as e
from simulation.scripts.run_regression import manifest
from simulation.scripts.audit_e02_inputs import assess


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export',type=Path); parser.add_argument('--config',type=Path)
    parser.add_argument('--output',type=Path); parser.add_argument('--campaign',action='store_true')
    a=parser.parse_args()
    if a.export and (a.config or a.output or a.campaign): parser.error('Export is a separate operation')
    if not a.export and (not a.config or not a.output): parser.error('--config and --output required')
    dest=a.export or a.output
    if dest.exists(): parser.error('Refusing overwrite')
    before=manifest(); start=time.perf_counter()
    inputs=e.p.load_inputs(e.p.ROOT/'scenarios/stage_12a1_shared_timeline.json')
    d,x,eyes,_=e.p.prepare_reference(inputs)
    if a.export:
        a.export.parent.mkdir(parents=True,exist_ok=True); a.export.write_text(json.dumps(e.export_reference(d,x,eyes),indent=2,allow_nan=False)+'\n'); return 0
    raw=a.config.read_bytes(); config=e.validate(json.loads(raw)); configs=[config]
    if a.campaign:
        light=deepcopy(config); light['name']='90kg-person-20kg-equipment'; light['person']['mass_kg']=90.; light['equipment']['mass_kg']=20.; configs.append(light)
        mount=deepcopy(config); mount['name']='eyes-20mm-forward'
        for side in e.p.SIDES: mount['geometry'][side+'_eye_lower_local_m'][2]+=.02
        configs.append(mount)
        parts=deepcopy(config); parts['name']='12S3P-12to1'; parts['drive']['gearbox_ratio']=12.; parts['battery'].update(series=12,parallel=3); configs.append(parts)
    a.output.mkdir(parents=True); (a.output/'input.json').write_bytes(raw); rows=[]
    for c in configs:
        t=time.perf_counter(); print('prepare '+c['name'],flush=True)
        row=dict(name=c['name'],inputs=c,execution_completed=False,input_execution_passed=False,motion_targets_passed=False,failure=None)
        try:
            dynamic,state,fit,report=e.prepare(d,x,eyes,c); row['initialization']=report
            if report['ready']:
                world=e.energy.EnergyWorld(dynamic,e.p.ascent.Case('e02_'+c['name']),state,fit)
                # Bounded run with source checks only at natural chunk boundaries.
                while not world.finished:
                    if time.perf_counter()-t>600: raise TimeoutError('E02 ten-minute case budget')
                    world.advance(min(200,world.steps-world.index+1))
                result=world.result(); row.update(summary=result.summary,energy=world.energy,samples=result.samples,
                    execution_completed=result.summary['completed'] and not result.summary['support_release_occurred'])
                row.update(assess(row))
            else: row['failure']='Initialization did not settle within declared bounds; motion not run'
        except Exception as ex: row['failure']=str(ex)
        row['elapsed_s']=time.perf_counter()-t; rows.append(row)
        (a.output/'partial.json').write_text(json.dumps(rows,indent=2,allow_nan=False))
        print(json.dumps({k:v for k,v in row.items() if k not in ('samples','inputs','initialization')}),flush=True)
    report=dict(rows=rows,sources_unchanged=before==manifest(),input_unchanged=raw==a.config.read_bytes(),source_manifest=before,
                elapsed_s=time.perf_counter()-start,hardware_predictive=False,scope='E02 supported input propagation, initialization and nominal smoke cases, not architecture qualification')
    report['input_interface_passed']=report['sources_unchanged'] and report['input_unchanged'] and all(r['input_execution_passed'] for r in rows)
    report['all_motion_targets_passed']=all(r['motion_targets_passed'] for r in rows)
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)); return 0 if report['input_interface_passed'] else 1


if __name__=='__main__': raise SystemExit(main())

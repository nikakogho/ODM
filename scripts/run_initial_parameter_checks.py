"""Fresh-state sensitivity of the full instantaneous receiver/person plant.

All variants retain supplied physical values, including strap rest lengths,
cable preload and current. They are deliberately not re-equilibrated.
"""
import argparse
import copy
from dataclasses import replace,asdict
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_initial_state as initial,receiver_design_inputs as inputs,artifact_json
from scripts.run_selected_regression import sources


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('design','input','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    def snapshot():return {**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in (a.design,a.input)}}
    before=snapshot();model,design_doc=inputs.parse(a.design.read_bytes());_,_,doc=initial.parse(a.input.read_bytes(),model)
    carrier=model.base.drive.mechanical.carrier
    if carrier.dry_mass!=40. or carrier.dry_inertia!=(10.,15.,10.) or any(carrier.drum_center) or any(carrier.outlet) or any(doc['values']['equipment_v']):
        p.error('This sensitivity campaign requires the centered stationary 40 kg reference; the state constructor itself is general')
    command=doc['command'];cases=[];a.output.mkdir(parents=True)
    for name,kg,inertia,offset,tilt in (('reference',40.,(10.,15.,10.),0.,False),('lighter',35.,(10.,15.,10.),0.,False),
            ('compact_inertia',40.,(1.5,1.5,2.4),0.,False),('offset_person',40.,(10.,15.,10.),.05,False),
            ('offset_person_compact',40.,(1.5,1.5,2.4),.05,False),
            ('tilted_equipment',40.,(10.,15.,10.),0.,True),('tilted_equipment_compact',40.,(1.5,1.5,2.4),0.,True)):
        mechanical=model.base.drive.mechanical
        m=replace(model,base=replace(model.base,drive=replace(model.base.drive,
            mechanical=replace(mechanical,carrier=replace(mechanical.carrier,dry_mass=kg,dry_inertia=inertia)))))
        values=json.loads(json.dumps(doc['values']));values['person_q'][0]+=offset
        if tilt:values['equipment_q'][3:6]=[.04,0.,.05]
        y,construction=initial.build(m,values)
        dy,row=initial.receiver.evaluate(m,y,float(command['duty']),tuple(map(float,command['capacities_Nm'])),
            **{key:command[key] for key in ('connected','isolated','dump')})
        d=m.base.drive_size;p=m.base.person.size
        result=dict(name=name,model=asdict(m),values=values,construction=construction,
                    equipment_acceleration=dy[9:18].tolist(),person_acceleration=dy[d+p:d+2*p].tolist(),
                    equipment_angular_acceleration_world_rad_s2=(initial.carrier.frames(m.base.drive.mechanical.carrier,y[:9])[1]@dy[9:18]).tolist(),
                    current_derivative_A_s=float(dy[d-12]),strap_loads=row['strap_loads'],modes=row['modes'],
                    finite=bool(np.all(np.isfinite(dy))),receiver_power_balance=float(row['receiver_power_balance']),
                    internal_port_balance=float(row['internal_port_balance']))
        cases.append(result);(a.output/f'{name}.json').write_text(artifact_json.dumps(result),encoding='utf-8')
        fresh_design=copy.deepcopy(design_doc);fresh_design['name']=f'Explicit assumed parameter case: {name}'
        fresh_design['person_design']['model']=asdict(m.base)
        fresh_design['person_design']['provenance']['drive']=dict(status='assumed',source=f'Fresh sensitivity case {name}; not a selected or measured package')
        parsed,_=inputs.parse(artifact_json.dumps(fresh_design).encode())
        if parsed!=m:raise ValueError('Exact fresh parameter model required')
        fresh_input=copy.deepcopy(doc);fresh_input['name']=f'Fresh parameter state: {name}';fresh_input['values']=values
        for key in ('equipment_q','person_q'):
            fresh_input['provenance'][key]=dict(status='assumed',source=f'Explicit fresh sensitivity pose {name}; no evolved state converted')
        recovered,_,_=initial.parse(artifact_json.dumps(fresh_input).encode(),parsed)
        if not np.array_equal(y,recovered):raise ValueError('Exact fresh parameter state required')
        (a.output/f'{name}-design.json').write_text(artifact_json.dumps(fresh_design),encoding='utf-8')
        (a.output/f'{name}-initial.json').write_text(artifact_json.dumps(fresh_input),encoding='utf-8')
        print({key:result[key] for key in ('name','equipment_acceleration','person_acceleration','finite')},flush=True)
    # This is a sensitivity check, not a performance or physical acceptance gate.
    stored_mass=carrier.density*(carrier.total_length-doc['values']['equipment_q'][6])
    expected_lighter_vertical=((40.+stored_mass)*cases[0]['equipment_acceleration'][1]+5.*abs(carrier.gravity[1]))/(35.+stored_mass)
    checks=dict(finite=all(row['finite'] for row in cases),sources_unchanged=before==snapshot(),
                independent_mass_acceleration_balance=abs(expected_lighter_vertical-cases[1]['equipment_acceleration'][1])<1e-9,
                mass_change_responds=abs(cases[1]['equipment_acceleration'][1]-cases[0]['equipment_acceleration'][1])>.01,
                symmetric_offset_has_no_equipment_torque=np.linalg.norm(cases[3]['equipment_acceleration'][3:6])<1e-10,
                offset_excites_person_rotation=np.linalg.norm(cases[3]['person_acceleration'][3:])>.001,
                tilt_excites_equipment_rotation=np.linalg.norm(cases[5]['equipment_acceleration'][3:6])>.001,
                inertia_changes_rotational_response=np.linalg.norm(np.array(cases[6]['equipment_acceleration'][3:6])-cases[5]['equipment_acceleration'][3:6])>.001,
                exact_strap_models=all(row['model']['base']['straps']==cases[0]['model']['base']['straps'] for row in cases),
                explicit_nonequilibrium=all(not row['construction']['equilibrium_solved'] for row in cases))
    report=dict(passed=all(checks.values()),checks=checks,cases=[row['name'] for row in cases],source_manifest=before,
                independently_expected_lighter_vertical_acceleration_m_s2=expected_lighter_vertical,
                scope='Seven explicitly assumed instantaneous parameter/pose cases. No elapsed dynamics, equilibrium solve, controller adaptation, compact rotor accounting, operating envelope or hardware qualification.')
    (a.output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8');print({key:value for key,value in report.items() if key!='source_manifest'})
    if not report['passed']:raise SystemExit(1)

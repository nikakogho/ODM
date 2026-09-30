"""Strict, source-bound JSON continuation contract for the rotating experiment."""
from dataclasses import asdict,fields,is_dataclass
import hashlib,json,platform
from pathlib import Path
import numpy as np
import scipy,numba
from experiments import variational_winding as w,variational_electrical as d,variational_hybrid as h,variational_environment as e
from simulation.src.odm_sim.r30_winding_inputs import reference

ROOT=Path(__file__).resolve().parents[1]


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(value):return hashlib.sha256(canonical(value).encode()).hexdigest()


def sources():
    paths=list((ROOT/'experiments').glob('*.py'))+list((ROOT/'simulation/src/odm_sim').glob('*.py'))+[Path(__file__).resolve(),ROOT/'scripts/variational_dissipation.py',ROOT/'scripts/cable_bending.py',ROOT/'scripts/cable_self_contact.py',ROOT/'scripts/arrow_mass_solve.py',ROOT/'scripts/sparse_winding_mass.py',ROOT/'work/r11_self_contact.py']
    paths.append(ROOT/'scripts/n09_constraint_solve.py')
    paths.append(ROOT/'scripts/n09_initialized_bdf.py')
    paths.append(ROOT/'scripts/n09_open_frame.py')
    paths.append(ROOT/'scripts/n09_driven_held_block.py')
    paths.append(ROOT/'scripts/n09_zero_slip_join.py')
    paths.extend(ROOT/'scripts'/name for name in ('n09_helix_storage.py','n09_single_layer_storage.py','n09_phased_carriage.py'))
    paths.append(ROOT/'scripts/n09_viscosity_kernel.py')
    paths.append(ROOT/'scripts/n09_mesh_contract.py')
    paths.append(ROOT/'scripts/n09_rolling_guide.py')
    paths.append(ROOT/'scripts/n09_rolling_guide_kernel.py')
    paths.append(ROOT/'scripts/n09_swivel_body.py')
    paths.append(ROOT/'scripts/n10_drive_loss.py')
    paths.append(ROOT/'scripts/n10_mesh.py')
    paths.append(ROOT/'scripts/n10_thermal.py')
    paths.append(ROOT/'scripts/n10_pneumatic.py')
    paths.append(ROOT/'scripts/n10_viscous_restriction.py')
    paths.append(ROOT/'scripts/n10_valves.py')
    paths.append(ROOT/'scripts/n10_dump.py')
    paths.append(ROOT/'scripts/n10_inverter.py')
    paths.append(ROOT/'scripts/n10_fixed_bank_jacobian.py')
    paths.extend(ROOT/'scripts'/name for name in ('n10_internal_piston_port.py','n10_internal_condensation.py','n10_piston_dynamics.py'))
    paths.extend(ROOT/'scripts'/name for name in ('n10_caliper_bank.py','n10_regulated_supply.py','n10_relief_port.py','n10_gas_wall.py','n10_caliper_body_heat.py'))
    paths.append(ROOT/'scripts/n09_guide_profile.py')
    paths.extend(ROOT/'scripts'/name for name in ('n09_rolling_tangent.py','n09_held_block.py','n09_error_scales.py'))
    paths.extend(ROOT/'scripts'/name for name in ('passive_rate_quadrature.py','n09_ledger_quadrature.py','physical_increment_jacobian.py'))
    paths.extend(ROOT/'scripts'/name for name in ('n09_spring_kernel.py','n09_air_kernel.py','n09_held_tangent.py','n09_free_tangent.py'))
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def runtime():return dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,numba=numba.__version__)


def restore(template,data):
    if isinstance(template,d.piston_law.Pistons):
        if not isinstance(data,dict) or set(data)!={'masses','offsets','axes'} or not isinstance(data['masses'],list) or not 1<=len(data['masses'])<=4:raise ValueError('Exact one-to-four owned piston records required')
        k=len(data['masses'])
        return d.piston_law.Pistons(restore((.25,)*k,data['masses']),restore(((0.,0.,0.),)*k,data['offsets']),restore(((0.,1.,0.),)*k,data['axes']))
    if isinstance(template,d.bank_law.Parameters):
        if not isinstance(data,dict) or set(data)!={f.name for f in fields(template)}:raise ValueError('Exact caliper-bank parameter fields required')
        supply=restore(template.supply,data['supply']);k=supply.count
        if not isinstance(data['active_calipers'],list):raise ValueError('Explicit active caliper list required')
        special={'supply','valves','active_calipers','piston_axes_local','relief','walls','bodies'}
        relief=None if data['relief'] is None else restore(d.bank_law.relief_port.Parameters(),data['relief'])
        walls=None if data['walls'] is None else restore(d.bank_law.wall_port.Parameters(),data['walls'])
        bodies=None if data['bodies'] is None else restore(d.bank_law.body_port.Parameters((1.,)*k,(0.,)*k),data['bodies'])
        return d.bank_law.Parameters(supply=supply,valves=restore(template.valves,data['valves']),active_calipers=tuple(data['active_calipers']),piston_axes_local=restore(((0.,1.,0.),)*k,data['piston_axes_local']),relief=relief,walls=walls,bodies=bodies,**{key:restore(getattr(template,key),data[key]) for key in data if key not in special})
    if isinstance(template,d.dump_law.Parameters):
        if not isinstance(data,dict) or set(data)!={f.name for f in fields(template)}:raise ValueError('Exact dump parameter fields required')
        return d.dump_law.Parameters(**data)
    if isinstance(template,d.Model):
        expected={f.name for f in fields(template)}
        if not isinstance(data,dict) or set(data)!=expected:raise ValueError('Exact drive model fields required')
        optional={'drive_loss':d.losses.Parameters(),'mesh_contact':d.mesh_law.Parameters(),'thermal':d.thermal_law.Parameters(),'pneumatic':d.pneumatic_law.Brake(),'valves':d.valve_law.Parameters(),'dump':d.dump_law.Parameters(),'inverter':d.inverter_law.Parameters()}
        optional['pneumatic_mount']=d.piston_law.Pistons((.25,),((0.,0.,0.),),((0.,1.,0.),))
        optional['caliper_bank']=d.bank_law.Parameters()
        return d.Model(**{k:(None if data[k] is None else restore(optional[k],data[k])) if k in optional else restore(getattr(template,k),data[k]) for k in expected})
    if isinstance(template,w.Model):
        expected={f.name for f in fields(template)}
        if not isinstance(data,dict) or set(data)!=expected:raise ValueError('Exact mechanical model fields required')
        values={}
        for k in expected:
            if k in ('mesh_offsets','mesh_fractions','mesh_domain'):
                if not isinstance(data[k],list) or any(type(x) not in (int,float) or not np.isfinite(x) for x in data[k]):raise ValueError('Finite material partition arrays required')
                values[k]=tuple(data[k])
            else:values[k]=restore(getattr(template,k),data[k])
        return w.Model(**values)
    if is_dataclass(template):
        expected={f.name for f in fields(template)}
        if not isinstance(data,dict) or set(data)!=expected:raise ValueError('Exact dataclass fields required')
        return type(template)(**{k:restore(getattr(template,k),data[k]) for k in expected})
    if isinstance(template,tuple):
        if not isinstance(data,list) or len(data)!=len(template):raise ValueError('Exact tuple dimensions required')
        return tuple(restore(t,v) for t,v in zip(template,data))
    if type(template) is bool:
        if type(data) is not bool:raise ValueError('Boolean required')
    elif type(template) in (int,float):
        if type(data) not in (int,float) or not np.isfinite(data) or (type(template) is int and type(data) is not int):raise ValueError('Finite correctly typed number required')
    elif type(data) is not type(template):raise ValueError('Exact field type required')
    return data


def commands(rows,model=None):
    if not isinstance(rows,list) or not rows:raise ValueError('Complete command schedule required')
    previous=-1.
    pneumatic=model is not None and model.pneumatic is not None
    bank=model is not None and model.caliper_bank is not None
    for row in rows:
        required={'time','request','clutch_capacity','brake_capacity','isolated'}|({'pneumatic_control'} if pneumatic else set())|({'dump_fault'} if model is not None and model.dump is not None else set())
        if model is not None and model.inverter is not None:required.add('inverter_powered')
        if bank:required.update(('bank_controls','bank_regulator_fault'))
        if bank and model.caliper_bank.relief is not None:required.add('bank_relief_fault')
        if not isinstance(row,dict) or set(row)!=required:raise ValueError('Exact command fields required')
        if 'dump_fault' in row and row['dump_fault'] not in ('none','open','short'):raise ValueError('Explicit dump fault schedule required')
        if 'inverter_powered' in row and type(row['inverter_powered']) is not bool:raise ValueError('Explicit inverter control-power schedule required')
        if pneumatic:
            if row['brake_capacity'] is not None:raise ValueError('Pneumatic schedule cannot prescribe phantom brake torque')
            restore(d.pneumatic_law.Control(),row['pneumatic_control'])
        if bank:
            if row['brake_capacity'] is not None or not isinstance(row['bank_controls'],list) or len(row['bank_controls'])!=model.caliper_bank.supply.count or row['bank_regulator_fault'] not in ('healthy','open','closed'):raise ValueError('Complete physical bank schedule required')
            for control in row['bank_controls']:restore(d.pneumatic_law.Control(),control)
            if model.caliper_bank.relief is not None and row['bank_relief_fault'] not in ('healthy','open','closed'):raise ValueError('Explicit relief fault schedule required')
        for k in (('time','request','clutch_capacity') if pneumatic or bank else ('time','request','clutch_capacity','brake_capacity')):
            if type(row[k]) not in (int,float) or not np.isfinite(row[k]):raise ValueError('Finite command required')
        capacities=(row['clutch_capacity'],) if pneumatic or bank else (row['clutch_capacity'],row['brake_capacity'])
        if row['time']<=previous or row['time']<0 or min(capacities)<0 or type(row['isolated']) is not bool:raise ValueError('Ordered physical command schedule required')
        previous=row['time']
    if rows[0]['time']!=0:raise ValueError('Initial command at zero required')
    return rows


def pack(model,environment,state,schedule,*,dt,energy_reference):
    d.validate(model,state.drive);commands(schedule,model)
    if environment.mechanical!=model.mechanical:raise ValueError('Shared mechanical parameter ownership required')
    if not np.isfinite(dt) or not 0<dt<=model.electrical.transfer.dt:raise ValueError('Bounded dt required')
    payload=dict(schema='variational-restart-v3',parameter_status='provisional-not-measured',model=asdict(model),springs=[asdict(s) for s in environment.springs],dissipation=asdict(environment.dissipation),bending=asdict(environment.bending),self_contact=asdict(environment.self_contact),state=asdict(state),schedule=schedule,dt=dt,energy_reference=energy_reference,sources=sources(),runtime=runtime())
    envelope=dict(payload=payload,sha256=digest(payload))
    unpack(canonical(envelope))
    return envelope


def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('Duplicate JSON key')
        result[key]=value
    return result


def unpack(text):
    envelope=json.loads(text,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Nonfinite JSON')))
    if not isinstance(envelope,dict) or set(envelope)!={'payload','sha256'} or digest(envelope['payload'])!=envelope['sha256']:raise ValueError('Restart integrity mismatch')
    p=envelope['payload'];expected={'schema','parameter_status','model','springs','dissipation','bending','self_contact','state','schedule','dt','energy_reference','sources','runtime'}
    if set(p)!=expected or p['schema']!='variational-restart-v3' or p['parameter_status']!='provisional-not-measured':raise ValueError('Unsupported restart schema or provenance')
    if p['sources']!=sources() or p['runtime']!=runtime():raise ValueError('Source/runtime mismatch')
    model=restore(d.Model(w.Model(),d.electrical.from_inputs(reference())),p['model'])
    springs=tuple(restore(e.Spring(e.Point('upper'),e.Point('hook'),0.,0.),row) for row in p['springs']);environment=e.Environment(model.mechanical,springs,restore(e.dissipation.Parameters(),p['dissipation']),restore(e.bending.Parameters(),p['bending']),restore(e.self_contact.Parameters(),p['self_contact']))
    raw=p['state']
    if set(raw)!={'drive','modes','projection_work','events'}:raise ValueError('Complete hybrid state required')
    template_length=sum(model.mechanical.mesh_domain)/2 if model.mechanical.mesh_offsets else 1.
    drive=restore(d.initial(model,length=template_length),raw['drive']);d.validate(model,drive)
    modes=raw['modes']
    if modes is not None and (not isinstance(modes,list) or len(modes)!=2 or any(type(x) is not int or x not in (-1,0,1,2) for x in modes)):raise ValueError('Invalid hybrid modes')
    if modes is not None:
        static=[i for i,value in enumerate(modes) if value==0]
        expected_mode='both' if len(static)==2 else 'clutch' if static==[0] else 'brake' if static==[1] else 'free'
        if drive.mode!=expected_mode:raise ValueError('Mechanical and hybrid static modes disagree')
    if type(raw['projection_work']) not in (int,float) or not np.isfinite(raw['projection_work']):raise ValueError('Projection ledger required')
    if not isinstance(raw['events'],list):raise ValueError('Event history required')
    events=[];previous=-1.
    for event in raw['events']:
        required={'time','bracket_end','reason','before','after'}
        if not isinstance(event,dict) or not required<=set(event) or set(event)-required-{'bracket_start'}:raise ValueError('Exact event record required')
        if event['reason'] not in ('interval_reselection','capacity','capacity_activation','zero_slip'):raise ValueError('Known event reason')
        for key in ('time','bracket_end','bracket_start'):
            if key in event and (type(event[key]) not in (int,float) or not np.isfinite(event[key]) or event[key]<0):raise ValueError('Finite event times')
        for key in ('before','after'):
            if not isinstance(event[key],list) or len(event[key])!=2 or any(type(x) is not int or x not in (-1,0,1,2) for x in event[key]):raise ValueError('Exact event modes required')
        if 'bracket_start' in event and not event['bracket_start']<=event['time']<=event['bracket_end']:raise ValueError('Event lies outside bracket')
        if not previous<=event['time']<=drive.time or event['bracket_end']<event['time']:raise ValueError('Event ordering')
        event={**event,'before':tuple(event['before']),'after':tuple(event['after'])};events.append(event);previous=event['time']
    state=h.State(drive,None if modes is None else tuple(modes),raw['projection_work'],tuple(events))
    commands(p['schedule'],model)
    if type(p['dt']) not in (float,int) or not 0<p['dt']<=model.electrical.transfer.dt:raise ValueError('Bounded dt')
    if type(p['energy_reference']) not in (float,int) or not np.isfinite(p['energy_reference']):raise ValueError('Persistent finite energy reference')
    return model,environment,state,p['schedule'],p['dt'],p['energy_reference']

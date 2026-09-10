"""One explicit physical-input contract for the two winding/drive benchmarks.

This maps parameters; it does not dynamically couple the two models. All
numeric fields use SI units as named/documented in the component dataclasses.
Derived reflected inertia is intentionally not an independently editable input.
"""
from copy import deepcopy
from dataclasses import asdict,fields
import hashlib
import json
from . import r14_transfer_1d as transfer
from . import r08_geared_circuit as drive
from .measurement_record import unique_object
from .stage12a2_energy_ports import finite

PHYSICAL={'motor_mass_kg','motor_outer_radius_m','motor_axial_inertia_kg_m2',
          'gear_ratio','gear_output_inertia_kg_m2','drum_hardware_mass_kg'}
MESH={'stiffness_nm_per_rad','damping_nm_s_per_rad','output_viscous_nm_s_per_rad'}
TRANSFER={f.name for f in fields(transfer.Parameters)}-{'drive_output_referred_inertia'}
CIRCUIT={f.name for f in fields(drive.Circuit)}-{'inertia'}
SECTIONS={'physical','transfer','circuit','mesh'}


def reference():
    t=asdict(transfer.Parameters(winding_width=.08,output_inertia=.0006,
                               retrieval_tail_force=.5,output_brake_capacity=10.,automatic_hold_brake=True))
    t.pop('drive_output_referred_inertia')
    c=asdict(drive.Circuit());c.pop('inertia')
    return dict(schema_version=1,name='provisional-winding-fixture',
                provenance={key:'Provisional numerical input; not measured or application-qualified' for key in SECTIONS},
                physical=dict(motor_mass_kg=1.4,motor_outer_radius_m=.0315,motor_axial_inertia_kg_m2=.0002,
                              gear_ratio=16.,gear_output_inertia_kg_m2=.0088,drum_hardware_mass_kg=.8),
                transfer=t,circuit=c,mesh=dict(stiffness_nm_per_rad=100.,damping_nm_s_per_rad=.1,output_viscous_nm_s_per_rad=.0001))


def validate(document):
    if not isinstance(document,dict) or set(document)!=SECTIONS|{'schema_version','name','provenance'}:
        raise ValueError('Unknown or missing winding input sections')
    if type(document['schema_version']) is not int or document['schema_version']!=1:
        raise ValueError('Winding schema version 1 required')
    if not isinstance(document['name'],str) or not document['name'].strip(): raise ValueError('Input name required')
    if not isinstance(document['provenance'],dict) or set(document['provenance'])!=SECTIONS:
        raise ValueError('Every input section needs declared provenance')
    if any(not isinstance(v,str) or not v.strip() for v in document['provenance'].values()):
        raise ValueError('Nonempty provenance required; a label is not independent verification')
    for section,keys in (('physical',PHYSICAL),('transfer',TRANSFER),('circuit',CIRCUIT),('mesh',MESH)):
        if not isinstance(document[section],dict) or set(document[section])!=keys:
            raise ValueError(section+': unknown or missing inputs; derived inertia cannot be overridden')
    p=document['physical']
    for key,value in p.items():finite(value,key,positive=True)
    for key,value in document['mesh'].items():finite(value,key,positive=key=='stiffness_nm_per_rad',nonnegative=key!='stiffness_nm_per_rad')
    limit=p['motor_mass_kg']*p['motor_outer_radius_m']**2
    if p['motor_axial_inertia_kg_m2']>limit: raise ValueError('Motor axial inertia exceeds mass/radius upper bound')
    reflected=p['motor_axial_inertia_kg_m2']*p['gear_ratio']**2+p['gear_output_inertia_kg_m2']
    finite(reflected,'derived output-referred drive inertia',positive=True)
    t=transfer.Parameters(**document['transfer'],drive_output_referred_inertia=reflected)
    if not t.winding_width:raise ValueError('This contract selects the winding-drum topology')
    if t.output_inertia>p['drum_hardware_mass_kg']*t.winding_flange**2:
        raise ValueError('Drum hardware inertia exceeds declared mass/radius upper bound')
    c=drive.Circuit(**document['circuit'],inertia=p['motor_axial_inertia_kg_m2'])
    m=document['mesh']
    drive.Model(circuit=c,ratio=p['gear_ratio'],output_inertia=p['gear_output_inertia_kg_m2'],
                mesh_stiffness=m['stiffness_nm_per_rad'],mesh_damping=m['damping_nm_s_per_rad'],
                output_viscous=m['output_viscous_nm_s_per_rad'])
    return deepcopy(document)


def parse(raw):
    if not isinstance(raw,bytes) or len(raw)>65536:raise ValueError('Input must be bytes within 64 KiB')
    return validate(json.loads(raw,object_pairs_hook=unique_object))


def models(document):
    doc=validate(document);p=doc['physical'];m=doc['mesh']
    reflected=p['motor_axial_inertia_kg_m2']*p['gear_ratio']**2+p['gear_output_inertia_kg_m2']
    t=transfer.Parameters(**doc['transfer'],drive_output_referred_inertia=reflected)
    g=drive.Model(circuit=drive.Circuit(**doc['circuit'],inertia=p['motor_axial_inertia_kg_m2']),
                  ratio=p['gear_ratio'],output_inertia=p['gear_output_inertia_kg_m2'],
                  mesh_stiffness=m['stiffness_nm_per_rad'],mesh_damping=m['damping_nm_s_per_rad'],
                  output_viscous=m['output_viscous_nm_s_per_rad'])
    digest=hashlib.sha256(json.dumps(doc,sort_keys=True,allow_nan=False).encode()).hexdigest()
    return t,g,dict(input_sha256=digest,motor_axial_inertia_kg_m2=g.circuit.inertia,
                    gear_output_inertia_kg_m2=g.output_inertia,gear_ratio=g.ratio,
                    derived_drive_output_inertia_kg_m2=reflected,
                    initial_radius_and_inertia=transfer.geometry(t,t.initial_length)[:2],
                    hardware_predictive=False,scope='Consistent benchmark parameters, not a dynamic join or calibrated machine')

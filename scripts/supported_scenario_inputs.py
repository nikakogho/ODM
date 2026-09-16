"""Explicit dimensions/part parameters for a preattached brake-held reference.

This initializes a new scenario only. Never use it to reset a live lifecycle.
"""
from dataclasses import asdict,replace
import json,math
import numpy as np
from scripts import flux_hybrid_checkpoint as checkpoint

h=checkpoint.hybrid
TOP={'schema','person_mass_kg','carried_dry_mass_kg','free_length_m','gravity_m_s2','brake_capacity_Nm','initial_ocv_V','mechanical','gear','receiver','provenance'}
PROVENANCE={'mechanical','gear','receiver','initial_conditions'}


def example():
    m=h.drive.Model();mechanical=asdict(replace(m.mechanical,material=h.drive.rigid.reel.f.Material(2.5e6,.015),cells=4,winding=h.drive.rigid.reel.storage.Winding()))
    del mechanical['dry_mass'];del mechanical['gravity']
    return dict(schema='supported-scenario-v1',person_mass_kg=120.,carried_dry_mass_kg=40.,free_length_m=1.,gravity_m_s2=9.81,brake_capacity_Nm=150.,initial_ocv_V=50.,mechanical=mechanical,gear=asdict(replace(m.gear,mesh_stiffness=1e5)),receiver=dict(stiffness=1e5,damping=100.),provenance={k:dict(status='assumed',source='Provisional numerical reference; not measured assembly data',units='SI') for k in sorted(PROVENANCE)})


def read(text):
    if not isinstance(text,str) or len(text)>100000:raise ValueError('Bounded scenario JSON')
    data=json.loads(text,object_pairs_hook=checkpoint.base.contract.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Finite scenario JSON')))
    validate(data);return data


def validate(data):
    if not isinstance(data,dict) or set(data)!=TOP or data['schema']!='supported-scenario-v1':raise ValueError('Complete exact supported scenario fields')
    for name in ('person_mass_kg','carried_dry_mass_kg','free_length_m','gravity_m_s2','brake_capacity_Nm','initial_ocv_V'):
        value=data[name]
        if type(value) not in (float,int) or not math.isfinite(value) or value<0 or (name!='carried_dry_mass_kg' and value==0):raise ValueError('Finite positive SI scenario inputs')
    provenance=data['provenance']
    if not isinstance(provenance,dict) or set(provenance)!=PROVENANCE:raise ValueError('Complete provisional provenance groups')
    for record in provenance.values():
        if not isinstance(record,dict) or set(record)!={'status','source','units'} or record['status'] not in ('assumed','catalogue') or record['units']!='SI' or not isinstance(record['source'],str) or not record['source'].strip():raise ValueError('Declared SI assumptions or catalogue sources; measured data require the evidence importer')
    m=h.drive.Model();raw=data['mechanical'];expected=set(asdict(m.mechanical))-{'dry_mass','gravity'}
    if not isinstance(raw,dict) or set(raw)!=expected:raise ValueError('Explicit geometry and material fields; no duplicate mass/gravity aliases')
    template=replace(m.mechanical,winding=h.drive.rigid.reel.storage.Winding() if raw['winding'] is not None else None)
    mechanical=checkpoint.base.contract.restore(template,{**raw,'dry_mass':data['person_mass_kg']+data['carried_dry_mass_kg'],'gravity':[0.,-data['gravity_m_s2'],0.]})
    gear=checkpoint.base.contract.restore(m.gear,data['gear'])
    receiver=data['receiver']
    if not isinstance(receiver,dict) or set(receiver)!={'stiffness','damping'}:raise ValueError('Explicit receiver stiffness/damping')
    env=h.drive.rigid.environment_port.Environment(**receiver)
    if not 0<data['free_length_m']<mechanical.total_length or not gear.circuit.empty_voltage<=data['initial_ocv_V']<=gear.circuit.full_voltage:raise ValueError('Initial material and battery state within explicit domains')
    return mechanical,gear,env


def initial(data):
    mechanical,gear,env=validate(data);n=mechanical.cells;length=data['free_length_m'];rho=mechanical.material.density;gravity=data['gravity_m_s2']
    carrier=mechanical.dry_mass+rho*(mechanical.total_length-length)
    tension=gravity*(carrier+rho*length*(np.arange(n)+.5)/n);g=np.zeros((n,3));g[:,1]=1+tension/mechanical.material.ea
    m=h.drive.Model(mechanical=mechanical,gear=gear);s=h.initial(m,length=length,speed=0.,gradient=(0.,1.,0.));y=np.asarray(s.physical).copy();size=14+6*n
    y[14:14+3*n]=g.ravel();y[8:11]=length*g.mean(axis=0);y[size+4:size+6]=data['initial_ocv_V']
    force=gravity*(carrier+rho*length+mechanical.hook_mass);anchor=y[8:11]+np.array([0.,force/env.stiffness,0.])
    m=replace(m,environment=replace(env,anchor=tuple(map(float,anchor))))
    row=h.drive.evaluate(m,y,caps=(0.,data['brake_capacity_Nm']))[1]
    if row['modes']!=(2,0):raise ValueError('Requested initial brake-held reference cannot hold this configuration')
    s=replace(s,physical=tuple(map(float,y)),modes=row['modes']);h.validate(m,s)
    return m,s,dict(configuration_sha256=checkpoint.base.contract.digest(data),person_mass_kg=data['person_mass_kg'],carried_dry_mass_kg=data['carried_dry_mass_kg'],brake_reaction_Nm=float(row['port_forces'][1]),geometry=h.drive.rigid.reel.geometry(mechanical,length),scope='New continuum-static preattached vertical reference, not exact discrete equilibrium or live-state reconfiguration; no rotating harness/launcher.')

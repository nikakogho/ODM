"""Nominal catalogue torque/wear screening, not brake qualification."""
from dataclasses import dataclass
import json,math


def scalar(value):
    if type(value) not in (int,float):raise ValueError('Native finite real required')
    try:result=float(value)
    except OverflowError as error:raise ValueError('Finite real required') from error
    if not math.isfinite(result):raise ValueError('Finite real required')
    return result


@dataclass(frozen=True)
class Caliper:
    braking_radius_offset_m:float
    reference_friction:float
    mass_kg:float
    total_pad_wear_m:tuple
    tangential_force_N:tuple

    def __post_init__(self):
        if scalar(self.braking_radius_offset_m)<0 or not 0<scalar(self.reference_friction)<=1 or scalar(self.mass_kg)<=0:
            raise ValueError('Physical radius offset, friction and mass required')
        if not isinstance(self.total_pad_wear_m,tuple) or not isinstance(self.tangential_force_N,tuple) or not 2<=len(self.total_pad_wear_m)==len(self.tangential_force_N)<=128:
            raise ValueError('Matching bounded immutable wear/force tables required')
        wear=tuple(map(scalar,self.total_pad_wear_m));force=tuple(map(scalar,self.tangential_force_N))
        if wear[0]!=0 or any(b<=a for a,b in zip(wear,wear[1:])) or any(v<0 for v in force) or force[0]<=0 or any(b>a for a,b in zip(force,force[1:])):
            raise ValueError('Increasing wear and nonincreasing nonnegative force required')


def assess(spec,*,disc_diameter_m,total_pad_wear_m,friction_coefficient,required_torque_Nm,count=1):
    if not isinstance(spec,Caliper):raise ValueError('Explicit caliper specification required')
    diameter,wear,mu,required=map(scalar,(disc_diameter_m,total_pad_wear_m,friction_coefficient,required_torque_Nm))
    if type(count) is not int or not 1<=count<=16:raise ValueError('Bounded integer caliper count required')
    radius=diameter/2-spec.braking_radius_offset_m
    if radius<=0 or not 0<=wear<=spec.total_pad_wear_m[-1] or not 0<=mu<=1 or required<=0:
        raise ValueError('Positive braking radius, supported wear, bounded friction and positive demand required')
    for i in range(len(spec.total_pad_wear_m)-1):
        lo,hi=spec.total_pad_wear_m[i:i+2]
        if lo<=wear<=hi:
            weight=(wear-lo)/(hi-lo)
            force=spec.tangential_force_N[i]*(1-weight)+spec.tangential_force_N[i+1]*weight
            break
    force*=mu/spec.reference_friction
    torque=count*force*radius
    return dict(braking_radius_m=radius,tangential_force_per_caliper_N=force,nominal_torque_Nm=torque,
        required_torque_Nm=required,nominal_margin_Nm=torque-required,nominal_ratio=torque/required,
        nominal_demand_met=torque>=required,caliper_only_mass_kg=count*spec.mass_kg,
        qualification=False,scope='Catalogue wear nodes, assumed linear interpolation and friction scaling. No safety factor, minimum rating, fit, heat, actuation or hardware approval.')


def parse(raw):
    if not isinstance(raw,bytes) or len(raw)>131072:raise ValueError('Bounded JSON bytes required')
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError('Duplicate field')
            result[key]=value
        return result
    doc=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('Finite JSON required')))
    if not isinstance(doc,dict) or set(doc)!={'schema','name','units','specification','sources'} or doc['schema']!='disc-caliper-catalogue-v1' or doc['units']!='SI' or not isinstance(doc['name'],str) or not doc['name'].strip():raise ValueError('Explicit named SI catalogue document required')
    data=doc['specification']
    if not isinstance(data,dict) or set(data)!=set(Caliper.__dataclass_fields__):raise ValueError('Exact specification fields required')
    if not isinstance(doc['sources'],list) or not doc['sources']:raise ValueError('Explicit source references required')
    for row in doc['sources']:
        if not isinstance(row,dict) or set(row)!={'url','sha256','description'} or any(not isinstance(row[k],str) or not row[k].strip() for k in row):raise ValueError('Typed source metadata required')
        if len(row['sha256'])!=64 or any(c not in '0123456789abcdef' for c in row['sha256']):raise ValueError('Source SHA256 required')
    for key in ('total_pad_wear_m','tangential_force_N'):
        if not isinstance(data[key],list):raise ValueError('Explicit table arrays required')
    spec=Caliper(**{**data,**{key:tuple(data[key]) for key in ('total_pad_wear_m','tangential_force_N')}})
    return spec,doc

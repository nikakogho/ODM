"""Named caliper inventory -> body-principal moving-piston parameters.

Pure input/ownership mapping, not moving-flow qualification or CAD. Provisional
cylindrical pistons use the assumed pneumatic area/mass and declared density.
Their intrinsic tensor stays in the rigid inventory (orientation is fixed);
only translation changes through the existing point-mass correction.
"""
from dataclasses import replace
import numpy as np
from scripts import n10_internal_piston_port as piston,n10_caliper_bank as bank,n04_model as assembly


def build(config,model,report,parameters,mounts):
    if not isinstance(parameters,bank.Parameters) or not isinstance(mounts,list) or len(mounts)!=parameters.supply.count:raise ValueError('One complete named mount per caliper required')
    fields={'component','position_component_m','axis_component','piston_density_kg_m3','stroke_bounds_m'}
    names=[r['component'] for r in mounts if isinstance(r,dict) and set(r)==fields]
    if len(names)!=len(mounts) or len(set(names))!=len(names):raise ValueError('Unique exact named mount records required')
    rows={r['name']:r for r in config['package']['components']};P=assembly.mp.rotation_matrix(report['carrier_principal_to_assembly']);origin=assembly.mp.array(report['carrier_origin_assembly_m'],(3,))
    other_moving=set(config.get('traverse',{}).get('moving_components',()))|set(config.get('swivel',{}).get('components',()))
    if other_moving.intersection(names):raise ValueError('Caliper mount cannot silently share an independently moving owner')
    mass=parameters.supply.caliper.piston_mass;radius=np.sqrt(parameters.supply.caliper.piston_area/np.pi);offsets=[];axes=[];checks=[];intrinsic=np.zeros((3,3))
    active=[]
    for i,mount in enumerate(mounts):
        name=mount['component']
        if name not in rows or name not in report['dry_owner_names'] or rows[name]['group']!='caliper' or rows[name]['owner']!='equipment':raise ValueError('Inventoried stationary caliper component required')
        row=rows[name];position=np.asarray(mount['position_component_m'],dtype=float);axis=np.asarray(mount['axis_component'],dtype=float);stroke=np.asarray(mount['stroke_bounds_m'],dtype=float);rho=mount['piston_density_kg_m3']
        if position.shape!=(3,) or axis.shape!=(3,) or stroke.shape!=(2,) or not np.all(np.isfinite(np.r_[position,axis,stroke])) or abs(np.linalg.norm(axis)-1)>1e-12 or stroke[0]>=stroke[1]:raise ValueError('Finite component-local point, unit axis and ordered stroke bounds required')
        if type(rho) not in (int,float) or not np.isfinite(rho) or rho<=0:raise ValueError('Positive declared piston material density required')
        g=parameters.supply.caliper;closed=-g.spring_preload/(g.spring_stiffness+g.pad_stiffness)
        if stroke[0]>closed or stroke[1]<g.stop_position:raise ValueError('Mount envelope excludes nominal pneumatic travel')
        thickness=mass/(rho*np.pi*radius**2)
        radial=radius*np.sqrt(np.maximum(0.,1-axis**2));extent=radial+thickness/2*abs(axis)
        endpoints=np.array([position+axis*s for s in stroke]);required=np.max(abs(endpoints),axis=0)+extent;clearance=np.asarray(row['dimensions_m'])/2-required
        if min(clearance)<0:raise ValueError('Piston cylinder/travel exceeds caliper proxy envelope: '+name)
        axial=.5*mass*radius**2;transverse=mass*(3*radius**2+thickness**2)/12;J=transverse*np.eye(3)+(axial-transverse)*np.outer(axis,axis)
        component=assembly.component(row,config['package']);local=piston.Pistons((mass,),(tuple(position),),(tuple(axis),))
        piston.residual_inventory(local,component.mass_kg,np.array(component.inertia_kg_m2)-J)
        R=np.array(row['rotation']);offsets.append(tuple(P.T@(np.array(row['center_m'])+R@position-origin)));axes.append(tuple(P.T@R@axis));intrinsic+=P.T@R@J@R.T@P
        if name.startswith(config['active_side']+'_'):active.append(i)
        checks.append(dict(component=name,piston_mass_kg=mass,radius_m=float(radius),thickness_m=float(thickness),envelope_clearance_m=clearance.tolist(),intrinsic_inertia_component=J.tolist(),scope='Provisional cylinder and box envelope; no port, spring, slot or mounting qualification'))
    if tuple(active)!=parameters.active_calipers:raise ValueError('Active caliper indices disagree with actual active-side ownership')
    mount=piston.Pistons((mass,)*len(mounts),tuple(offsets),tuple(axes))
    piston.residual_inventory(mount,model.mechanical.dry_mass,np.diag(model.mechanical.dry_inertia)-intrinsic)
    return replace(parameters,piston_axes_local=tuple(axes)),mount,checks

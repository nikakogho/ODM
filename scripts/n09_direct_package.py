"""Provisional direct-exit package; explicit added mass, no final fit/price seal."""
import copy,math
from dataclasses import asdict
import numpy as np
from scripts import n04_model as a,n09_single_layer_route as route,n09_direct_exit_route as direct,n09_rolling_guide as rolling,n09_mesh_contract as mesh,artifact_json


def reference(contact_cells=16,free_span=8.):
    if contact_cells not in (8,16,32,48):raise ValueError('Declared direct-guide contact meshes required')
    r=route.Route();c=a.reference();c['package']['drum']['width_m']=r.width
    # A local material window around the entire finite bend avoids spending
    # most contact cells on the preceding straight incoming span.
    L=free_span+direct.geometry(r,free_span)['internal_m']
    offsets=np.r_[np.linspace(0.,.10,5),np.linspace(.10,.18,contact_cells+1)[1:],np.full(4,.18)]
    fractions=np.r_[np.zeros(5+contact_cells),np.linspace(0.,1.,5)[1:]]
    offsets[-4:]=.18*(1-fractions[-4:])
    part=mesh.Partition(tuple(offsets),tuple(fractions),.6+direct.geometry(r,.6)['internal_m'],16.+direct.geometry(r,16.)['internal_m'])
    c['cable'].update(cells=part.cells,partition=asdict(part),ea_N=250000.,initial_length_m=float(L),initial_stretch=1.,direction=[0.,1.,0.])
    rows=c['package']['components'];template=copy.deepcopy(rows[-1]);active=None
    for row in rows:
        if row['name']=='frame_guards':row.update(center_m=[0.,.47,0.],dimensions_m=[.60,.02,.50])
    def add(name,group,mass,center,dims,source):
        row=copy.deepcopy(template);row.update(name=name,group=group,mass_kg=mass,center_m=list(center),dimensions_m=list(dims),owner='equipment',
            source=source,mass_basis='provisional-catalogue-and-geometry',rotation=np.eye(3).tolist());rows.append(row);return row
    for side,sign in [('left',-1),('right',1)]:
        center=np.array([sign*.20,0.,0.]);g=direct.geometry(r,free_span if side=='left' else .6)
        for row in rows:
            if not row['name'].startswith(side+'_'):continue
            if row['group'] in ('motor','gear','limiter','drum','disc','interfaces','caliper','rope'):
                row['center_m'][0]=center[0]
                positions={'motor':.55,'gear':.415,'limiter':.30,'interfaces':.23,'disc':-.235,'caliper':-.235}
                if row['group'] in positions:row['center_m'][1]=positions[row['group']]
            elif row['group']=='launcher':row['center_m']=[center[0],.55,.15]
            elif row['group']=='projectile':row['center_m']=[center[0],.75,.15]
        G=center+g['guide_center'];axis=g['guide_axis']
        guide_rotation=np.column_stack((np.cross([0.,1.,0.],axis),[0.,1.,0.],axis)).tolist()
        block=add(side+'_guide_block','guide',.292,G,[.07,.10,.032],'60 mm sheave mass class; assumed profile, not exact rated product');block['rotation']=guide_rotation
        mount=add(side+'_guide_mount','guide_mount',.1,G+.03*axis,[.05,.08,.008],'Provisional plate and fastener allocation');mount['rotation']=guide_rotation
        nut=add(side+'_traverse_nut','traverse_nut',.2,G+[.05,0.,.03],[.048,.04,.048],'Thomson 16x5 KGF-D mass class; mount/drawing unconfirmed')
        add(side+'_carriage','carriage',.25,G+[.03,0.,.03],[.08,.08,.025],'Provisional carriage/slide allocation; not strength-rated')
        screw_mass=1.38*.50
        screw=add(side+'_traverse_screw','traverse_screw',screw_mass,[nut['center_m'][0],0.,nut['center_m'][2]],[.016,.50,.016],'16x5 screw class at 1.38 kg/m; uniform-equivalent inertia, no critical-speed qualification')
        add(side+'_traverse_rails','traverse_rails',.65,[G[0],0.,G[2]+.06],[.06,.50,.02],'Provisional rail/support allocation')
        add(side+'_traverse_bearings','traverse_bearings',.35,[nut['center_m'][0],-.25,nut['center_m'][2]],[.07,.54,.06],'Two supports combined envelope/mass; exact split and clearance pending')
        add(side+'_traverse_belt_guard','traverse_transmission',.30,[center[0],.23,.10],[.20,.08,.22],'Provisional pulleys, belt and guard allocation; not massless')
        if side=='left':active=(center,g,screw_mass)
    center,g,screw_mass=active;c['package']=a.package.derived(c['package'])
    c['outlet_assembly_m']=(center+g['pickup']).tolist();c['gravity_m_s2']=[0.,-9.81,0.]
    radial=np.asarray(g['pickup']);radial[1]=0.;radial/=r.radius
    c['single_layer']=dict(pitch_m=r.pitch,reserve_turns=r.reserve_turns,radial_direction_assembly=radial.tolist())
    c['traverse']=dict(moving_components=['left_guide_block','left_guide_mount','left_traverse_nut','left_carriage'],rotating_component='left_traverse_screw',
        rotating_inertia_kg_m2=.5*screw_mass*.008**2,screw_lead_m=.005,drum_teeth=22,screw_teeth=20)
    c['guide_rotor']=dict(component_name='left_guide_block',axis_assembly=g['guide_axis'].tolist(),inertia_kg_m2=.00002)
    guide=asdict(rolling.Guide((0.,0.,0.),outer_radius=.030,groove_major_radius=.032,groove_minor_radius=.006,half_width=.007));guide.pop('center')
    c['rolling_guide']={**guide,'center_assembly_m':(center+g['guide_center']).tolist(),'quadrature_order':16}
    c['provenance']['geometry']='Direct-exit single-layer candidate; relocated equipment with explicit traverse allocations; clearance/strength/cost not sealed'
    c['provenance']['winding']='Deposited no-slip helix with exact material moments and phased finite guide; winding prestrain/grip unmeasured'
    from scripts.n09_open_frame import apply
    c,_=apply(c)
    return artifact_json.normalize(c)

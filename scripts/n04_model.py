"""N03 package -> existing variational runtime, one active line, other stowed.

This is an explicit reduced-fidelity integration contract. No second independent
battery, phantom 40 kg carrier or hard-coded package tensor is introduced.
"""
import copy,itertools,math
from dataclasses import asdict,replace
import numpy as np
from scipy.spatial.transform import Rotation
from scripts import n03_package as package,mass_properties as mp,variational_restart as restart
from experiments import variational_winding as w,variational_environment as e,variational_electrical as d,variational_hybrid as h
from simulation.src.odm_sim.r30_winding_inputs import reference as old_electrical


def reference():
    electrical=d.electrical.from_inputs(old_electrical())
    gear=replace(electrical.gear,ratio=25.,output_inertia=.002,mesh_stiffness=10000.)
    electrical=replace(electrical,gear=gear,transfer=replace(electrical.transfer,drive_output_referred_inertia=.002,dt=1e-5),current_limit=100.)
    return dict(schema='n04-input-v1',package=package.derived(package.reference()),active_side='left',
        cable=dict(cells=1,ea_N=10000.,density_kg_m=.015,total_length_m=20.,packing=.8,initial_length_m=8.,initial_stretch=1.0001,direction=[0.,1.,0.]),
        person=dict(mass_kg=120.,dimensions_m=[.4,1.7,.25],center_assembly_m=[0.,-.45,-.28]),
        rotors=dict(motor_J_kg_m2=.0002,gear_and_limiter_J_kg_m2=.002,output_interface_J_kg_m2=.00075),
        gravity_m_s2=[0.,0.,0.],outlet_assembly_m=[-.15,.08,.10],
        straps=[dict(chassis_assembly_m=[x,0.,-.20],person_local_m=[x,.25,0.],rest_m=.20,stiffness_N_m=20000.,damping_N_s_m=100.) for x in (-.12,.12)],
        electrical=asdict(electrical),
        provenance=dict(status='conditional-assumed',geometry='N03 editable box and annular proxies',
            winding='Continuous rope-centreline annulus outside the barrel surface; discrete layer radius differences are retained in report, not silently equated',
            rotor_values='Within declared allocation bounds, not measured. Sweep before mission acceptance.',
            person='Rigid-body reduction; articulation and fitted harness remain N11',
            runtime='Existing variational common-stage current/mesh/winding model; no ALE state substitution'))


def principal(tensor):
    values,axes=np.linalg.eigh(mp.inertia_tensor(tensor))
    # Stable, near-assembly-axis labelling rather than sorted eigenvalue labels.
    order=max(itertools.permutations(range(3)),key=lambda p:sum(abs(axes[i,p[i]]) for i in range(3)))
    axes=axes[:,order];values=values[list(order)]
    for i in range(3):
        if axes[i,i]<0:axes[:,i]*=-1
    if np.linalg.det(axes)<0:axes[:,-1]*=-1
    mp.rotation_matrix(axes)
    return values,axes


def component(row,doc):
    """Geometry-derived axial moments replace the matching box approximation."""
    mass=row['mass_kg'];dims=row['dimensions_m'];tensor=mp.box_inertia(mass,dims)
    if row['shape']=='uniform_annulus_y':tensor=mp.annulus_y_inertia(mass,dims,row['bore_diameter_m'])
    g=doc['drum']
    if row['group']=='drum':
        core=g['core_radius_m'];outer=core+g['barrel_wall_m'];flange=g['flange_radius_m'];width=g['width_m'];t=g['flange_thickness_m']
        barrel=math.pi*(outer**2-core**2)*width*g['material_density_kg_m3'];plates=mass-barrel
        transverse=barrel*(3*(core**2+outer**2)+width**2)/12+plates*(3*(core**2+flange**2)+t**2)/12+plates*((width+t)/2)**2
        tensor=np.diag([transverse,g['hardware_spin_inertia_kg_m2'],transverse])
    elif row['group']=='disc':
        radius=g['disc_diameter_m']/2;t=g['disc_thickness_m']
        tensor=np.diag([mass*(3*radius**2+t**2)/12,g['disc_spin_inertia_kg_m2'],mass*(3*radius**2+t**2)/12])
    elif row['group']=='traverse_screw':
        radius=dims[0]/2;length=dims[1]
        if abs(dims[2]-dims[0])>1e-12:raise ValueError('Cylindrical traverse screw envelope required')
        tensor=np.diag([mass*(3*radius**2+length**2)/12,.5*mass*radius**2,mass*(3*radius**2+length**2)/12])
    return mp.Component(mass,tuple(row['center_m']),tuple(map(tuple,tensor)),tuple(map(tuple,row['rotation'])))


def build(config,backend='compiled'):
    c=copy.deepcopy(config)
    template=reference()
    if set(c)-{'guide_rotor','rolling_guide','single_layer','traverse','swivel','drive_loss','mesh_contact','thermal','pneumatic','valves','dump','inverter','caliper_bank','inventory_reduction'}!=set(template) or c['schema']!='n04-input-v1':raise ValueError('Exact N04 input contract')
    for group in ('cable','person','rotors','provenance'):
        if not isinstance(c[group],dict) or set(c[group])-({'partition'} if group=='cable' else set())!=set(template[group]):raise ValueError('Exact nested input fields: '+group)
    if not isinstance(c['straps'],list) or not c['straps']:raise ValueError('Explicit nonempty strap geometry')
    for strap in c['straps']:
        if not isinstance(strap,dict) or set(strap)!=set(template['straps'][0]):raise ValueError('Exact strap input fields')
    if c['provenance']['status']!='conditional-assumed':raise ValueError('Measured claims require evidence importer')
    doc=package.derived(c['package']);inventory=package.audit(doc);side=c['active_side']
    reduction=c.get('inventory_reduction')
    if reduction is not None:
        expected_keys={'schema','package_digest','gas_mode','route_mode','claim'}
        if not isinstance(reduction,dict) or set(reduction)!=expected_keys or reduction['schema']!='n04-sealed-reduction-v1':raise ValueError('Exact explicit inventory reduction contract')
        if reduction['package_digest']!=restart.digest(doc):raise ValueError('Reduction must name the unchanged whole package')
        if reduction['gas_mode']!='sealed-initial-mass' or reduction['route_mode']!='equivalent-one-cell' or reduction['claim']!='diagnostic-not-full-mission-qualification':raise ValueError('Named diagnostic reduction only')
        if c['cable']['cells']!=1 or any(k in c for k in ('caliper_bank','pneumatic','valves','single_layer','traverse','swivel','rolling_guide','guide_rotor')):raise ValueError('Sealed rigid inventory reduction cannot coexist with flowing or separately moving reduced owners')
        if 'air_inventory' not in doc:raise ValueError('This reduction requires an explicit initial gas inventory')
    if ('air_inventory' in doc or any(r['group']=='pneumatic_gas' for r in doc['components'])) and reduction is None:
        raise ValueError('Initial gas inventory snapshot requires variable-mass ownership before runtime use')
    if side not in ('left','right'):raise ValueError('One named active line')
    rows=doc['components'];get=lambda group:next(r for r in rows if r['name'].startswith(side+'_') and r['group']==group)
    geometry=doc['drum'];rope=c['cable'];human=c['person'];rotors=c['rotors']
    if geometry['shaft_axis']!=[0,1,0]:raise ValueError('Explicit coaxial Y-axis topology required')
    for key in ('ea_N','density_kg_m','total_length_m','packing','initial_length_m','initial_stretch'):mp.positive_mass(rope[key])
    if not 0<rope['initial_length_m']<rope['total_length_m'] or rope['initial_stretch']<1:raise ValueError('Admissible initial inventory and straight cable stretch')
    if not np.isclose(get('rope')['mass_kg'],rope['density_kg_m']*rope['total_length_m'],atol=1e-12,rtol=0):raise ValueError('Active rope inventory disagrees with cable inputs')
    direction=mp.array(rope['direction'],(3,))
    if abs(np.linalg.norm(direction)-1)>1e-12:raise ValueError('Unit cable direction')
    gravity=tuple(mp.array(c['gravity_m_s2'],(3,)))
    for value in rotors.values():mp.positive_mass(value)
    # Bounds apply to rotation about local Y; a future non-coaxial assembly
    # requires its own actual transmission mapping, not an unnoticed axis edit.
    for group in ('motor','gear','limiter','drum','disc','interfaces'):
        if not np.allclose(np.asarray(get(group)['rotation'])@np.array([0,1,0]),[0,1,0],rtol=0,atol=1e-12):raise ValueError('Non-coaxial drive requires explicit transmission')
        if not np.allclose(np.asarray(get(group)['center_m'])[[0,2]],np.asarray(get('drum')['center_m'])[[0,2]],rtol=0,atol=1e-12):raise ValueError('Offset shafts require explicit transmission')
    for groups,key in ((('motor',),'motor_J_kg_m2'),(('gear','limiter'),'gear_and_limiter_J_kg_m2'),(('interfaces',),'output_interface_J_kg_m2')):
        # The frozen component tensor must contain the dynamic axial inertia.
        # This stricter admissibility check prevents subtracting an impossible
        # internal rotor from a convenient but incompatible housing proxy.
        axial=sum(np.asarray(component(get(g),doc).inertia_kg_m2)[1,1] for g in groups)
        if rotors[key]>axial:raise ValueError('Rotor inertia exceeds declared component axial moment: '+key)
    dry_rows=[r for r in rows if r['owner']=='equipment' or (r['owner'] in ('projectile','variable_rope') and not r['name'].startswith(side+'_'))]
    dry=mp.combine(component(r,doc) for r in dry_rows)
    jd=geometry['hardware_spin_inertia_kg_m2']+geometry['disc_spin_inertia_kg_m2']+rotors['output_interface_J_kg_m2']
    spin=jd+rotors['motor_J_kg_m2']+rotors['gear_and_limiter_J_kg_m2']
    carrier_tensor=np.asarray(dry.inertia_kg_m2)-spin*np.outer([0,1,0],[0,1,0])
    single=c.get('single_layer');traverse=c.get('traverse');traverse_J=0.;traverse_ratio=1.;moving=None
    if single is not None:
        if not isinstance(single,dict) or set(single)!={'pitch_m','reserve_turns','radial_direction_assembly'}:raise ValueError('Exact single-layer inputs')
        mp.positive_mass(single['pitch_m']);mp.positive_mass(single['reserve_turns'])
    if traverse is not None:
        if single is None or 'guide_rotor' not in c or 'rolling_guide' not in c:raise ValueError('Phased guide requires owned single-layer/guide geometry')
        if not isinstance(traverse,dict) or set(traverse)!={'moving_components','rotating_component','rotating_inertia_kg_m2','screw_lead_m','drum_teeth','screw_teeth'}:raise ValueError('Exact traverse ownership/phase inputs')
        names=traverse['moving_components']
        if not isinstance(names,list) or not names or len(names)!=len(set(names)) or c['guide_rotor']['component_name'] not in names:raise ValueError('Unique moving mass owners including guide required')
        moving_rows=[r for r in dry_rows if r['name'] in names]
        if len(moving_rows)!=len(names) or any(r['owner']!='equipment' for r in moving_rows):raise ValueError('Moving mass ownership mismatch')
        moving=mp.combine(component(r,doc) for r in moving_rows)
        for name in ('drum_teeth','screw_teeth'):
            if type(traverse[name]) is not int or traverse[name]<10:raise ValueError('Explicit positive integer pulley counts required')
        traverse_ratio=traverse['drum_teeth']/traverse['screw_teeth']
        if abs(mp.positive_mass(traverse['screw_lead_m'])*traverse_ratio-single['pitch_m'])>1e-12:raise ValueError('Screw transmission does not track winding pitch')
        spinning=[r for r in dry_rows if r['name']==traverse['rotating_component'] and r['owner']=='equipment']
        if len(spinning)!=1 or spinning[0]['name'] in names:raise ValueError('Separate rotating screw owner required')
        rotor=spinning[0];rr=np.asarray(rotor['rotation']);own=rr@np.asarray(component(rotor,doc).inertia_kg_m2)@rr.T
        if not np.allclose(rr@np.array([0.,1.,0.]),[0.,1.,0.],atol=1e-12,rtol=0):raise ValueError('Parallel traverse shaft required')
        traverse_J=mp.positive_mass(traverse['rotating_inertia_kg_m2'])
        if traverse_J>own[1,1]+1e-14:raise ValueError('Traverse rotor exceeds its inventoried axial inertia')
        mp.inertia_tensor(own-traverse_J*np.outer([0,1,0],[0,1,0]));carrier_tensor-=traverse_J*np.outer([0,1,0],[0,1,0])
    guide_rotor=c.get('guide_rotor');guide_J=0.;guide_axis=np.array([0.,0.,1.])
    if guide_rotor is not None:
        if not isinstance(guide_rotor,dict) or set(guide_rotor)!={'component_name','axis_assembly','inertia_kg_m2'}:raise ValueError('Exact owned guide rotor inputs')
        matches=[row for row in dry_rows if row['name']==guide_rotor['component_name'] and row['owner']=='equipment']
        if len(matches)!=1:raise ValueError('Guide rotor must belong to one inventoried equipment component')
        guide_axis=mp.array(guide_rotor['axis_assembly'],(3,));guide_J=mp.positive_mass(guide_rotor['inertia_kg_m2'])
        if abs(np.linalg.norm(guide_axis)-1)>1e-12:raise ValueError('Unit guide axis')
        row=matches[0];rotation=np.asarray(row['rotation']);own=rotation@np.asarray(component(row,doc).inertia_kg_m2)@rotation.T
        if guide_J>guide_axis@own@guide_axis:raise ValueError('Guide spin inertia exceeds its inventoried component moment')
        mp.inertia_tensor(own-guide_J*np.outer(guide_axis,guide_axis))
        carrier_tensor-=guide_J*np.outer(guide_axis,guide_axis)
    moments,P=principal(carrier_tensor);origin=np.asarray(dry.center_m)
    local=lambda point:tuple(P.T@(np.asarray(point)-origin))
    # Person and person-mounted harness have separate ownership from carrier.
    human_center=mp.array(human['center_assembly_m'],(3,));human_mass=mp.positive_mass(human['mass_kg'])
    bodyparts=[mp.Component(human_mass,tuple(human_center),tuple(map(tuple,mp.box_inertia(human_mass,human['dimensions_m']))))]
    bodyparts.extend(component(r,doc) for r in rows if r['owner']=='person_harness')
    body=mp.combine(bodyparts);body_moments,B=principal(body.inertia_kg_m2)
    mesh_inputs={}
    if 'partition' in rope:
        from scripts.n09_mesh_contract import Partition
        row=rope['partition']
        if not isinstance(row,dict) or set(row)!=set(Partition.__dataclass_fields__):raise ValueError('Exact material partition fields')
        part=Partition(tuple(row['offsets_m']),tuple(row['length_fractions']),row['minimum_length_m'],row['maximum_length_m'])
        mesh_inputs=dict(mesh_offsets=part.offsets_m,mesh_fractions=part.length_fractions,mesh_domain=(part.minimum_length_m,part.maximum_length_m))
    # The package core radius describes the metal shell INNER surface. The
    # winding coordinate describes rope CENTRELINES, not that metal radius.
    barrel_surface=geometry['core_radius_m']+geometry['barrel_wall_m']
    first_rope_center=barrel_surface+geometry['rope_diameter_m']/2
    winding_inputs={}
    if single is not None:
        winding_inputs=dict(winding_pitch=single['pitch_m'],winding_start_axial=-(geometry['width_m']-geometry['rope_diameter_m'])/2,
            winding_radial=tuple(P.T@mp.array(single['radial_direction_assembly'],(3,))),winding_reference_length=rope['initial_length_m'],winding_reserve_turns=single['reserve_turns'])
    if moving is not None:
        rh=math.hypot(first_rope_center,single['pitch_m']/(2*math.pi))
        winding_inputs.update(carriage_mass=moving.mass_kg,carriage_center=local(moving.center_m),
            carriage_slope=tuple(P.T@np.array([0.,-single['pitch_m']/(2*math.pi*rh),0.])),carriage_reference_length=rope['initial_length_m'],
            traverse_rotor_inertia=traverse_J,traverse_rotor_ratio=traverse_ratio)
    swivel_inputs={};swivel_config=c.get('swivel');swivel_owner=None
    if swivel_config is not None:
        if not isinstance(swivel_config,dict) or set(swivel_config)!={'components','pivot_assembly_m','axis_assembly','initial_yaw_rad'}:raise ValueError('Exact swivel ownership and geometry inputs')
        names=swivel_config['components']
        if not isinstance(names,list) or not names or len(set(names))!=len(names) or not guide_J or guide_rotor['component_name'] not in names or 'rolling_guide' not in c:raise ValueError('Owned guide and unique swivel components required')
        swrows=[r for r in dry_rows if r['name'] in names]
        if len(swrows)!=len(names) or any(r['owner']!='equipment' for r in swrows):raise ValueError('Swivel mass ownership mismatch')
        if moving is not None and not set(names).issubset(traverse['moving_components']):raise ValueError('Every swivel owner must share the carriage phase')
        if any(r['group'] in ('motor','gear','limiter','drum','disc','interfaces','traverse_screw') for r in swrows):raise ValueError('Existing drivetrain rotors cannot also be swivel owners')
        swivel_owner=mp.combine(component(r,doc) for r in swrows)
        tensor=np.asarray(swivel_owner.inertia_kg_m2)-guide_J*np.outer(guide_axis,guide_axis);mp.inertia_tensor(tensor)
        ax=mp.array(swivel_config['axis_assembly'],(3,));pivot=mp.array(swivel_config['pivot_assembly_m'],(3,))
        yaw=swivel_config['initial_yaw_rad']
        if type(yaw) not in (int,float) or not np.isfinite(yaw) or abs(yaw)>=np.pi:raise ValueError('Finite initial swivel angle inside declared chart')
        swivel_inputs=dict(swivel_mass=swivel_owner.mass_kg,swivel_center=local(swivel_owner.center_m),swivel_pivot=local(pivot),
            swivel_axis=tuple(P.T@ax),swivel_inertia=tuple((P.T@tensor@P).ravel()))
    mm=w.Model(cells=rope['cells'],ea=rope['ea_N'],density=rope['density_kg_m'],hook_mass=get('projectile')['mass_kg'],
        dry_mass=dry.mass_kg,dry_inertia=tuple(moments),total_length=rope['total_length_m'],core_radius=first_rope_center,
        width=geometry['width_m'],diameter=geometry['rope_diameter_m'],packing=rope['packing'],
        drum_axial_inertia=jd,motor_axial_inertia=rotors['motor_J_kg_m2'],gear_axial_inertia=rotors['gear_and_limiter_J_kg_m2'],
        drum_center=local(get('drum')['center_m']),outlet=local(c['outlet_assembly_m']),axis=tuple(P.T@np.array([0.,1.,0.])),
        gravity=gravity,person_mass=body.mass_kg,person_inertia=tuple(body_moments),
        guide_axial_inertia=guide_J,guide_axis=tuple(P.T@guide_axis),**mesh_inputs,**winding_inputs,**swivel_inputs)
    maximum_radius=math.sqrt(mm.core_radius**2+mm.diameter**2*mm.total_length/(4*mm.width*mm.packing))
    if single is not None:maximum_radius=mm.core_radius
    if maximum_radius+mm.diameter/2>geometry['flange_radius_m']:raise ValueError('Continuous-annulus storage exceeds flange allowance')
    electrical=restart.restore(d.electrical.from_inputs(old_electrical()),c['electrical'])
    loss=None if 'drive_loss' not in c else restart.restore(d.losses.Parameters(),c['drive_loss'])
    mesh=None if 'mesh_contact' not in c else restart.restore(d.mesh_law.Parameters(),c['mesh_contact'])
    thermal=None if 'thermal' not in c else restart.restore(d.thermal_law.Parameters(),c['thermal'])
    pneumatic=None if 'pneumatic' not in c else restart.restore(d.pneumatic_law.Brake(),c['pneumatic'])
    valves=None if 'valves' not in c else restart.restore(d.valve_law.Parameters(),c['valves'])
    dump=None if 'dump' not in c else restart.restore(d.dump_law.Parameters(),c['dump'])
    inverter=None if 'inverter' not in c else restart.restore(d.inverter_law.Parameters(),c['inverter'])
    m=d.Model(mm,electrical,backend,loss,mesh,thermal,pneumatic,valves,dump,inverter)
    straps=tuple(e.Spring(e.Point('upper',local(s['chassis_assembly_m'])),
        e.Point('person',tuple(B.T@(human_center+mp.array(s['person_local_m'],(3,))-body.center_m))),
        s['rest_m'],s['stiffness_N_m'],s['damping_N_s_m'],'tension') for s in c['straps'])
    env=e.Environment(mm,straps)
    if 'rolling_guide' in c:
        from scripts import n09_rolling_guide as rolling
        raw=c['rolling_guide']
        expected=(set(rolling.Guide.__dataclass_fields__)-{'center'})|{'center_assembly_m','quadrature_order'}
        optional={'swivel_viscous','swivel_coulomb','swivel_speed_regularization'} if swivel_config is None else set()
        if not isinstance(raw,dict) or set(raw)-expected or (expected-optional)-set(raw):raise ValueError('Exact rolling-guide configuration; swivel friction must be explicit for swivel inputs')
        g=rolling.Guide(center=local(raw['center_assembly_m']),**{k:v for k,v in raw.items() if k not in ('center_assembly_m','quadrature_order')})
        env=rolling.Environment(env,g,raw['quadrature_order'])
    q,v=w.initial(mm,length=rope['initial_length_m'],stretch=rope['initial_stretch'])
    q[:3]=origin;q[3:6]=Rotation.from_matrix(P).as_rotvec()
    if swivel_config is not None:q[mm.swivel_index]=swivel_config['initial_yaw_rad']
    for i,knot in enumerate(w.reference_knots(mm,rope['initial_length_m'])[1:]):q[7+3*i:10+3*i]=np.asarray(c['outlet_assembly_m'])+knot*rope['initial_stretch']*direction
    q[mm.size-8:mm.size-5]=body.center_m;q[mm.size-5:mm.size-2]=Rotation.from_matrix(B).as_rotvec()
    state=h.State(replace(d.initial(m,length=rope['initial_length_m']),q=tuple(q),v=tuple(v)))
    d.validate(m,state.drive)
    expected=human_mass+inventory['total_installed_kg']
    actual=mm.dry_mass+mm.person_mass+mm.hook_mass+mm.density*mm.total_length
    if abs(expected-actual)>1e-10:raise ValueError('Mass counted twice or lost')
    report=dict(total_mass_kg=actual,person_including_harness_kg=mm.person_mass,dry_carrier_kg=mm.dry_mass,
        active_projectile_kg=mm.hook_mass,active_rope_kg=mm.density*mm.total_length,
        dry_owner_names=[r['name'] for r in dry_rows],carrier_origin_assembly_m=origin.tolist(),carrier_principal_to_assembly=P.tolist(),
        carrier_rigid_tensor_before_axial_split=np.asarray(dry.inertia_kg_m2).tolist(),
        explicit_axial_moments=dict(drum=jd,motor=mm.motor_axial_inertia,gear=mm.gear_axial_inertia),
        explicit_guide_rotor=guide_rotor,
        explicit_swivel=None if swivel_owner is None else dict(components=swivel_config['components'],mass_kg=swivel_owner.mass_kg,reference_center_assembly_m=list(swivel_owner.center_m),rule='Replace phased reference translation and rigid residual tensor by finite-mass yaw; sheave axial spin remains owned separately'),
        explicit_traverse_rotor=dict(inertia_kg_m2=traverse_J,ratio=traverse_ratio,owner=None if traverse is None else traverse['rotating_component']),
        moving_mass_owner=None if moving is None else dict(components=traverse['moving_components'],mass_kg=moving.mass_kg,reference_center_assembly_m=list(moving.center_m),rule='Replace reference rigid translation by phased translation; not additional total mass'),
        continuous_maximum_radius_m=maximum_radius,
        winding_geometry=dict(schema='rope-centreline-annulus-v2',barrel_inner_radius_m=geometry['core_radius_m'],
            barrel_surface_radius_m=barrel_surface,first_rope_centerline_radius_m=first_rope_center,
            interpretation='A centreline continuum, not a resolved physical layer/crossover or winding pattern'),
        scope='One active line, opposite projectile/rope stowed as rigid box proxies; rigid person plus real rest-length straps; provisional rotor/geometry inputs. No launch, receiver or useful movement qualified.')
    if single is not None:report['winding_geometry'].update(schema='single-deposited-helix-v1',pitch_m=single['pitch_m'],material_radius_m=float(w.winding_radius(mm,rope['initial_length_m'])),reserve_turns=single['reserve_turns'],interpretation='Constrained no-slip deposited helix with exact material moments and moving takeoff; grip/prestrain not experimentally established')
    from simulation.src.odm_sim.e03_architecture import drum
    report['winding_reduction_comparison_scope']='Alternative annulus/discrete-layer radius comparison only; selected winding law is winding_geometry.schema'
    report['winding_reduction_comparison']=[dict(stored_m=stored,
        annulus_radius_m=math.sqrt(mm.core_radius**2+mm.diameter**2*stored/(4*mm.width*mm.packing)),
        layer_radius_m=drum(barrel_surface,geometry['flange_radius_m'],mm.width,mm.diameter,1.1,stored,mm.density,jd)['radius_m']) for stored in (4.,8.,12.,16.,20.) if stored<=mm.total_length]
    if 'caliper_bank' in c:
        from scripts import n10_bank_mount_geometry as mounting
        raw=c['caliper_bank'];default=asdict(d.bank_law.Parameters())
        if not isinstance(raw,dict) or set(raw) not in ({'parameters','mounts'},{'parameters','mounts','moving_pistons'}) or not isinstance(raw['parameters'],dict) or set(raw['parameters'])!=set(default)-{'piston_axes_local'}:raise ValueError('Exact named bank inputs; axes are derived from component geometry')
        moving=raw.get('moving_pistons',False)
        if type(moving) is not bool:raise ValueError('Explicit moving-piston selection required')
        if pneumatic is not None or valves is not None:raise ValueError('Named bank replaces aggregate pneumatic/valve ownership')
        # Assembly dimensions and orientation, not stale hand-entered body axes,
        # own the mapping. Placeholder unit axes exist only during validation.
        k=restart.restore(d.bank_law.supply.Parameters(),raw['parameters']['supply']).count
        parameters=restart.restore(d.bank_law.Parameters(),{**raw['parameters'],'piston_axes_local':[[0.,1.,0.] for _ in range(k)]})
        bank,mount,checks=mounting.build(c,m,report,parameters,raw['mounts'])
        m=replace(m,caliper_bank=bank,pneumatic_mount=mount if moving else None)
        drive=replace(d.initial(m,length=rope['initial_length_m']),q=tuple(q),v=tuple(v))
        # d.initial uses the mechanical reference pose. Rebuild the air state
        # at this actual assembly orientation before exposing the new state.
        drive=replace(drive,bank_state=tuple(map(float,d.bank_law.initial(bank,d.bank_gravity(m,q)))))
        state=h.State(drive);d.validate(m,drive)
        report['caliper_bank']=dict(mounts=asdict(mount),checks=checks,
            moving_bank_enabled=moving,required_fixed_housing_coordinates=[] if moving else list(range(6)),
            scope=('Sealed moving-piston bank; through-flow rejected.' if moving else 'Supported finite-flow bank; no moving gas join.')+' Package gas and supply inventory still require reconciliation.')
    if reduction is not None:
        report['inventory_reduction']=copy.deepcopy(reduction)
        report['scope']+=' EXPLICIT DIAGNOSTIC: gas is sealed rigid carried mass; guides and traverse are rigid inventory, cable route is equivalent one-cell; no physical air/clutch/guide mission qualification.'
    return m,env,state,report


def energy(m,env,state):return h.accounted(m,state)+env.potential(state.drive.q)


def source_manifest():
    from pathlib import Path
    import hashlib
    names=('scripts/n04_model.py','scripts/n04_runtime.py','scripts/n03_package.py','scripts/n02_feasibility.py','scripts/mass_properties.py','scripts/n10_bank_mount_geometry.py')
    return {**restart.sources(),**{name:hashlib.sha256((restart.ROOT/name).read_bytes()).hexdigest() for name in names}}


def pack(config,m,env,state,schedule,dt,energy_reference):
    from scripts.n09_rolling_guide import Environment as Rolling
    configured,configured_env,_,_=build(config,m.numerical_backend)
    if configured!=m or configured_env!=env:raise ValueError('Restart must retain the actual configured physical environment')
    base=env.base if isinstance(env,Rolling) else env
    payload=dict(schema='n04-owned-restart-v1',config=config,sources=source_manifest(),
        runtime=restart.pack(m,base,state,schedule,dt=dt,energy_reference=energy_reference))
    return dict(payload=payload,sha256=restart.digest(payload))


def unpack(encoded):
    import json
    obj=json.loads(encoded,object_pairs_hook=restart.unique)
    if set(obj)!={'payload','sha256'} or restart.digest(obj['payload'])!=obj['sha256']:raise ValueError('N04 restart integrity')
    p=obj['payload']
    if set(p)!={'schema','config','sources','runtime'} or p['schema']!='n04-owned-restart-v1' or p['sources']!=source_manifest():raise ValueError('N04 source contract')
    m,env,state,schedule,dt,base=restart.unpack(restart.canonical(p['runtime']))
    check,checkenv,_,report=build(p['config'],m.numerical_backend)
    from scripts.n09_rolling_guide import Environment as Rolling
    expected=checkenv.base if isinstance(checkenv,Rolling) else checkenv
    if check!=m or expected!=env:raise ValueError('N04 model/config disagreement')
    return p['config'],m,checkenv,state,schedule,dt,base,report

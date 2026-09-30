"""Editable provisional package and mass ownership; no manufactured-fit claim."""
import argparse,hashlib,json,math,copy
from pathlib import Path
import numpy as np
from scripts import mass_properties as mp
from scripts.n02_feasibility import Design,assess,brakes,ROOT


def reference():
    rows=[]
    def add(name,group,mass,center,dimensions,owner='equipment',basis='allocated',source='Provisional engineering allocation; not measured'):
        rows.append(dict(name=name,group=group,mass_kg=mass,center_m=center,dimensions_m=dimensions,
            owner=owner,mass_basis=basis,source=source,shape='uniform_box_proxy',price=None,
            price_status='unquoted',dimensions_status='provisional',rotation=np.eye(3).tolist()))
    aluminum=2700.;core=.04;width=.12;wall=.003;flange=.075;plate=.003
    barrel_mass=math.pi*((core+wall)**2-core**2)*width*aluminum
    flange_mass=2*math.pi*(flange**2-core**2)*plate*aluminum
    drum_mass=barrel_mass+flange_mass
    drum_J=.5*barrel_mass*(core**2+(core+wall)**2)+.5*flange_mass*(flange**2+core**2)
    disc_mass=math.pi*(.2032/2)**2*.0039624*7850.
    for side,sign in [('left',-1),('right',1)]:
        x=sign*.15
        add(side+'_motor','motor',1.4,[x,.395,0],[.063,.1,.063],basis='published_family',source='Flipsky 63100 family; exact shaft/revision unconfirmed')
        add(side+'_gear','gear',4.5,[x,.26,0],[.09,.14,.09],basis='published_class',source='Mito PLF80/90 25:1; envelope proxy, not verified drawing')
        add(side+'_limiter','limiter',2.48,[x,.145,0],[.11,.08,.11],basis='historical_catalogue',source='TL350-2 historical mass; coaxial envelope proxy, exact shaft/fit unconfirmed')
        add(side+'_drum','drum',drum_mass,[x,0,0],[.15,.126,.15],basis='geometry',source='Aluminium shell and two annular flanges, no hub/shaft; uniform-box transverse proxy')
        add(side+'_disc','disc',disc_mass,[x,-.075,0],[.2032,.0039624,.2032],basis='geometry',source='Solid steel disc; no slots or unsubstantiated weight reduction')
        for z in (-.145,.145):
            add(side+'_caliper_'+str(z),'caliper',2.49,[x,-.075,z],[.09,.09,.08],basis='published_class',source='PFS47 nominal caliper mass; exact occupied envelope requires drawing')
        add(side+'_hub_bearings_disconnect','interfaces',.75,[x,.085,0],[.10,.03,.10])
        add(side+'_launcher','launcher',1.5,[sign*.32,.15,.04],[.086,.425,.216],basis='published_comparator',source='ResQmax launcher catalogue class; not selected or qualified for wound-spool loads')
        add(side+'_projectile','projectile',.8,[sign*.32,-.15,.04],[.0603,.34,.0603],owner='projectile',basis='published_comparator',source='ResQmax standard projectile mass/size class; receiver compatibility and exact mass remain inputs')
        add(side+'_rope','rope',.3,[x,0,0],[.15,.12,.15],owner='variable_rope',source='20 m at assumed 0.015 kg/m; distributed/wound state owns actual geometry')
    add('battery','battery',2.5,[0,.22,-.20],[.10,.14,.16])
    add('esc_cooling','electrical',.8,[0,.27,.15],[.10,.10,.06])
    add('frame_guards','structure',2.,[0,.47,-.04],[.46,.02,.40])
    add('harness_connectors','harness',2.,[0,.0,-.28],[.40,.12,.12],owner='person_harness')
    add('brake_release_supply','release',1.,[0,.10,.19],[.10,.14,.08])
    add('wiring_sensors_contactors_remote','electrical',1.2,[0,.12,-.04],[.10,.06,.10])
    return dict(schema='n03-package-v1',name='conditional-direct-winding',components=rows,
        architecture=dict(cable='one winding drum per line through finite fairlead to projectile',
            torque_path=['motor','gearbox','limiter','synchronizing output disconnect','drum'],
            holding_path=['drum','disc','spring-applied calipers','frame','harness'],
            launch=dict(disconnect='open',brake='released with explicit drag',store='same drum, no reset'),
            capture=dict(disconnect='synchronize before lock',brake='actual ramp and heat'),
            retrieve=dict(disconnect='engaged',brake='released or service stopping',store='same drum, finite capacity'),
            hold=dict(disconnect='may open only after verified transfer',brake='applied downstream of disconnect')),
        drum=dict(core_radius_m=core,width_m=width,flange_radius_m=flange,rope_diameter_m=.005,
            barrel_wall_m=wall,flange_thickness_m=plate,material_density_kg_m3=aluminum,
            disc_diameter_m=.2032,disc_thickness_m=.0039624,disc_density_kg_m3=7850.,
            hardware_mass_kg=drum_mass,hardware_spin_inertia_kg_m2=drum_J,
            disc_mass_kg=disc_mass,disc_spin_inertia_kg_m2=.5*disc_mass*(.2032/2)**2,
            shaft_axis=[0,1,0],hardware_inertia_excludes='hub/shaft/disconnect pending explicit allocation'),
        sources=dict(motor='https://flipsky.net/products/flipsky-sensored-outrunner-brushless-dc-motor-battle-hardened-63100-140kv-170kv-190kv-5500w',
            gear='https://www.nbmito.com/product/straight-tooth-series/plf-series-planetary-gearbox.html',
            brake='https://www.wcbranham.com/brakes-caliper-disc/pneumatic-spring-applied-brakes/pfs47-series/4004-0222'),
        limitations=['Not a clearance-verified assembly; all occupied envelopes need drawings and moving-clearance review',
            'Launcher 500 J input is not demonstrated by a catalogue mass or a free-line range claim',
            'Hub/shaft/disconnect inertia must be bounded before launch acceptance',
        'No verified level-wind or dynamic brake duty','Exact motor shaft/flange variant unknown',
            'All prices unquoted; no cheapness claim','Harness proxy is not a fitted harness'])


def derived(doc):
    """Rebuild geometry-owned mass/inertia; dimensions cannot leave stale results."""
    doc=copy.deepcopy(doc);d=doc['drum']
    for k in ('core_radius_m','width_m','flange_radius_m','rope_diameter_m','barrel_wall_m',
              'flange_thickness_m','material_density_kg_m3','disc_diameter_m','disc_thickness_m','disc_density_kg_m3'):
        mp.positive_mass(d[k])
    core=d['core_radius_m'];outer=core+d['barrel_wall_m'];flange=d['flange_radius_m'];width=d['width_m']
    if outer>=flange:raise ValueError('Barrel must fit within flange')
    barrel=math.pi*(outer**2-core**2)*width*d['material_density_kg_m3']
    plates=2*math.pi*(flange**2-core**2)*d['flange_thickness_m']*d['material_density_kg_m3']
    d['hardware_mass_kg']=barrel+plates
    d['hardware_spin_inertia_kg_m2']=.5*barrel*(outer**2+core**2)+.5*plates*(flange**2+core**2)
    d['disc_mass_kg']=math.pi*(d['disc_diameter_m']/2)**2*d['disc_thickness_m']*d['disc_density_kg_m3']
    d['disc_spin_inertia_kg_m2']=.5*d['disc_mass_kg']*(d['disc_diameter_m']/2)**2
    for row in doc['components']:
        if row['group']=='drum':
            row['mass_kg']=d['hardware_mass_kg'];row['dimensions_m']=[2*flange,width+2*d['flange_thickness_m'],2*flange]
        if row['group']=='disc':
            row['mass_kg']=d['disc_mass_kg'];row['dimensions_m']=[d['disc_diameter_m'],d['disc_thickness_m'],d['disc_diameter_m']]
    return doc


def inertia_bounds(doc):
    """Worst corner radius of occupied boxes; not a measured inertia interval."""
    rows=[]
    for side in ('left','right'):
        for group in ('motor','gear','limiter','interfaces'):
            r=next(c for c in doc['components'] if c['name'].startswith(side+'_') and c['group']==group)
            dx,_,dz=r['dimensions_m']
            rows.append(dict(component=r['name'],shaft_axis_local=[0,1,0],
                spin_inertia_interval_kg_m2=[0.,r['mass_kg']*((dx/2)**2+(dz/2)**2)],
                spins_during_launch=group=='interfaces',
                basis='All allocated mass at the farthest box corner; zero is a bound, not a simulation value'))
    return rows


def audit(doc):
    if doc['schema']!='n03-package-v1':raise ValueError('Known package schema')
    rows=doc['components']
    recalculated=derived(doc)
    for a,b in zip(rows,recalculated['components']):
        if a['group'] in ('drum','disc') and (a['mass_kg']!=b['mass_kg'] or a['dimensions_m']!=b['dimensions_m']):
            raise ValueError('Stale geometry-derived component; call derived after edits')
    for key in ('hardware_mass_kg','hardware_spin_inertia_kg_m2','disc_mass_kg','disc_spin_inertia_kg_m2'):
        if doc['drum'][key]!=recalculated['drum'][key]:raise ValueError('Stale derived inertia')
    if not rows or len({r['name'] for r in rows})!=len(rows):raise ValueError('Unique components')
    allowed={'equipment','variable_rope','projectile','person_harness'}
    parts=[];owners={};bounds=[]
    for r in rows:
        if r['owner'] not in allowed or not r['source']:raise ValueError('Ownership/provenance')
        mass=mp.positive_mass(r['mass_kg']);dim=mp.array(r['dimensions_m'],(3,));center=mp.array(r['center_m'],(3,));rot=mp.rotation_matrix(r['rotation'])
        inertia=mp.annulus_y_inertia(mass,dim,r['bore_diameter_m']) if r['shape']=='uniform_annulus_y' else mp.box_inertia(mass,dim)
        parts.append(mp.Component(mass,center,inertia,rot))
        owners[r['owner']]=owners.get(r['owner'],0.)+mass
        ext=np.abs(rot)@(dim/2);bounds.append((center-ext,center+ext))
    full=mp.combine(parts);lo=np.min([b[0] for b in bounds],axis=0);hi=np.max([b[1] for b in bounds],axis=0)
    # Bounding boxes are diagnostics, never clearance certification. Overlap
    # between rope/drum, caliper/disc and supporting frame can be intentional.
    overlaps=[]
    for i,a in enumerate(rows):
        for j in range(i+1,len(rows)):
            if min(np.minimum(bounds[i][1],bounds[j][1])-np.maximum(bounds[i][0],bounds[j][0]))>0:
                overlaps.append([a['name'],rows[j]['name']])
    intentional={frozenset((side+'_drum',side+'_rope')) for side in ('left','right')}
    intentional|={frozenset((side+'_launcher',side+'_projectile')) for side in ('left','right')}
    unresolved=[pair for pair in overlaps if frozenset(pair) not in intentional]
    return dict(total_installed_kg=full.mass_kg,owner_mass_kg=owners,center_m=list(full.center_m),
        inertia_about_COM_kg_m2=full.inertia_kg_m2,envelope_dimensions_m=(hi-lo).tolist(),proxy_overlaps=overlaps,
        unresolved_proxy_overlaps=unresolved,proxy_clearances_pass=not unresolved,
        package_ready=False,hardware_ready=False,unpriced_components=[r['name'] for r in rows if r['price'] is None],
        dry_mass_contract='Equipment-only mass excludes rope, projectile and person-mounted harness; full inventory tensor cannot be copied into dry carrier.',
        status='diagnostic candidate with explicit unresolved packaging and launcher mechanism')


def rescreen(doc):
    spec=brakes.parse((ROOT/'simulation/configs/pfs47-catalogue-screen.json').read_bytes())[0]
    components=doc['components'];mass=lambda group:next(r['mass_kg'] for r in components if r['group']==group)
    rows=[]
    upper=next(r['spin_inertia_interval_kg_m2'][1] for r in inertia_bounds(doc) if r['spins_during_launch'])
    for speed in (13.,15.,20.):
        for extra in (0.,upper):
            geometry=doc['drum']
            d=Design(core_m=geometry['core_radius_m'],width_m=geometry['width_m'],flange_m=geometry['flange_radius_m'],
                disc_m=geometry['disc_diameter_m'],calipers_per_drive=2,dry_spool_kg=mass('drum'),
                dry_spool_spin_inertia_kg_m2=geometry['hardware_spin_inertia_kg_m2'],additional_output_inertia_kg_m2=extra,
                launcher_mass_kg=mass('launcher'),projectile_mass_kg=mass('projectile'),launch_speed_m_s=speed)
            row=assess(d,spec,angle_deg=30.)
            if abs(row['equipment_mass_kg']-audit(doc)['total_installed_kg'])>1e-10:raise ValueError('Package/screen mass mismatch')
            row['interface_inertia_bound']='upper' if extra else 'optimistic_zero'
            rows.append(row)
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--config',type=Path);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    doc=derived(json.loads(a.config.read_text()) if a.config else reference());r=audit(doc)
    a.output.mkdir(parents=True)
    for name,obj in [('package',doc),('audit',r),('rescreen',rescreen(doc)),('inertia-bounds',inertia_bounds(doc))]:
        (a.output/f'{name}.json').write_text(json.dumps(obj,indent=2,allow_nan=False),encoding='utf-8')
    print(r)

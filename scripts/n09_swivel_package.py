"""Explicit provisional swivel parts and support material for a loaded model.

Catalogue bearing masses, ideal machined annuli, flat yoke plates and tube
walls are owned once. Seats, bolted/welded joints and keeper geometry remain
unqualified. This is a conditional mechanics input, not a fabrication release.
"""
import copy,math
import numpy as np
from scripts import n09_direct_package as original,n09_direct_exit_route as direct,n09_single_layer_route as route,n11_tube_inventory as tubes,n04_model as a


def reference(contact_cells=16,free_span=8.,*,free_cells=8,ea_N=250000.,outward_shift=.12,side_shift=.05):
    c=original.reference(contact_cells,free_span,free_cells=free_cells,ea_N=ea_N,outward_shift=outward_shift,side_shift=side_shift)
    rows=c['package']['components'];template=copy.deepcopy(rows[0]);removed=[];new=[];yaw_names=[];moving=[];joint_notes=[]
    steel=7850.;aluminum=2700.;near=.06;spacing=.06;rear=near+spacing+.0085+.002+.011+.003;front=near-.0085-.003;shaft_front=.04
    for side in ('left','right'):
        length=free_span if side=='left' else .6;g=direct.geometry(route.Route(),length,outward_shift=outward_shift)
        guide=next(r for r in rows if r['name']==side+'_guide_block');C=np.asarray(guide['center_m']);n=np.asarray(g['guide_axis']);incoming=np.asarray(g['incoming_direction']);radial=np.cross(n,incoming)
        E=C-g['bend_radius_m']*radial;axial_frame=np.column_stack((n,incoming,np.cross(n,incoming)));plate_frame=np.column_stack((incoming,radial,n))
        old=next(r for r in rows if r['name']==side+'_guide_mount');removed.append(old['name'])
        own_yaw=[guide['name']];own_moving=[]
        def add(name,group,mass,center,dim,R,source,*,yaw=False,bore=None):
            r=copy.deepcopy(template);r.update(name=side+'_'+name,group=group,mass_kg=float(mass),center_m=np.asarray(center).tolist(),dimensions_m=list(dim),rotation=np.asarray(R).tolist(),
                shape='uniform_box_proxy' if bore is None else 'uniform_annulus_y',owner='equipment',mass_basis='provisional-explicit-geometry-or-catalogue',source=source,price=None,price_status='unquoted',dimensions_status='provisional')
            if bore is not None:r['bore_diameter_m']=bore
            new.append(r);own_moving.append(r['name'])
            if yaw:own_yaw.append(r['name'])
            return r
        def tube(name,outer,bore,lo,hi,density,*,yaw):
            mass=math.pi*(outer**2-bore**2)/4*(hi-lo)*density
            return add(name,'swivel_'+name,mass,E-(lo+hi)/2*incoming,[outer,hi-lo,outer],axial_frame,
                'Ideal machined annulus at assumed material density; seat/shoulder/fit/retention details not qualified',yaw=yaw,bore=bore)
        tube('pivot_shaft',.025,.010,shaft_front,rear,steel,yaw=True)
        tube('pivot_flange',.050,.025,shaft_front,shaft_front+.006,steel,yaw=True)
        tube('pivot_housing',.050,.042,front,rear,aluminum,yaw=False)
        for label,position in (('near',near),('far',near+spacing)):
            inner_mass=math.pi*(.030**2-.025**2)/4*.017*steel
            add('pivot_'+label+'_inner','swivel_bearing',inner_mass,E-position*incoming,[.030,.017,.030],axial_frame,
                'NA4905-XL 25 mm bore/30 mm inner raceway envelope: ideal steel inner ring. Its mass is subtracted from the 0.09 kg catalogue total; race grooves/rolling-element inertia remain approximate.',yaw=True,bore=.025)
            add('pivot_'+label+'_outer','swivel_bearing',.09-inner_mass,E-position*incoming,[.042,.017,.042],axial_frame,
                'Remainder of the same 0.09 kg NA4905-XL, assigned a uniform outer annulus; microscopic rolling-element inertia not resolved',bore=.030)
        thrust_start=near+spacing+.0085+.002
        for label,lo,yaw in (('fixed',thrust_start,False),('moving',thrust_start+.0055,True)):
            add('pivot_thrust_'+label,'swivel_bearing',.028,E-(lo+.00275)*incoming,[.042,.0055,.042],axial_frame,
                'Half of one NSK 51105 0.056 kg catalogue mass in each annular race envelope; roller distribution is an explicit approximation',yaw=yaw,bore=.025)
        for sign,label in ((-1,'minus'),(1,'plus')):
            dim=[.061,.060,.004]
            add('yoke_'+label,'swivel_yoke',steel*math.prod(dim),E-.0155*incoming+.015*radial+sign*.022*n,dim,plate_frame,
                'Unperforated 4 mm steel cheek/yoke plate; bores and fastener load introduction remain to be resolved',yaw=True)
        # Three butt-connected members. Secondary ends stop at the primary
        # outer face; no overlapping untrimmed wall volume is silently doubled.
        width=.04;wall=.003;half=width/2;reach=.055+side_shift;back=(front+rear)/2;drop=.045
        A=E-back*incoming-drop*radial;B=A+reach*n;D=C+reach*n;K=E+reach*n-drop*radial
        segments=[(A,B+half*n),(B+half*incoming,K+half*incoming),(K+half*radial,D)]
        for i,(start,end) in enumerate(segments):
            mass=aluminum*(width**2-(width-2*wall)**2)*np.linalg.norm(end-start)
            member=dict(name=side+'_swivel_brace_'+str(i),start_m=start.tolist(),end_m=end.tolist(),outer_width_m=width,wall_m=wall,mass_kg=float(mass),cross_axis_m=(incoming if i==0 else radial if i==1 else n).tolist())
            pieces=tubes.parts(member,template,aluminum);new.extend(pieces);own_moving.extend(r['name'] for r in pieces)
        # Small weld-material allocations have nonzero mass and stated size;
        # their strength and exact fillet geometry are not inferred from them.
        for i,center in enumerate((B,K)):
            mass=.5*.003**2*(4*width)*aluminum
            add('brace_weld_'+str(i),'swivel_joint',mass,center,[.046,.046,.046],plate_frame,
                'Equivalent 3 mm triangular fillet along one 160 mm perimeter; occupied box is a joint envelope, not solid geometry or weld strength')
        joint_notes.append(dict(side=side,housing_to_brace='Unqualified attachment at the underside of the housing; connection detail/fasteners not included',
            brace_to_carriage='Butted member end at carriage centre; attachment detail not included',
            yoke_to_flange='Intersecting flange/plate envelopes require actual clamped or machined joint; fasteners and fits not included',
            yoke_to_guide='Existing 0.292 kg guide block retained as a mass class, not a selected guide axle/bearing'))
        if side=='left':
            yaw_names=own_yaw;moving=own_moving
            c['swivel']=dict(components=yaw_names,pivot_assembly_m=E.tolist(),axis_assembly=incoming.tolist(),initial_yaw_rad=0.)
    c['package']['components']=[r for r in rows if r['name'] not in removed]+new
    c['traverse']['moving_components']=[r for r in c['traverse']['moving_components'] if r not in removed]+moving
    c['rolling_guide'].update(swivel_viscous=.001,swivel_coulomb=.002,swivel_speed_regularization=.01)
    c['package']=a.package.derived(c['package'])
    c['package']['limitations'].append('Swivel mount material is provisional: joint details, fasteners, guide axle/bearing, keeper and exact material/fit qualification remain open')
    c['provenance']['geometry']+='; extended route and explicit yaw/support material, not a completed retained guide'
    inventory=dict(new_parts=len(new),removed_parts=removed,added_material_mass_kg=sum(r['mass_kg'] for r in new),removed_mass_kg=.2,
        left_yaw_components=yaw_names,joint_notes=joint_notes,complete_inventory=False,retention_qualified=False,physical_parts_qualified=False)
    return c,inventory

"""Four nonoverlapping box walls reproduce an ideal untrimmed square tube.

Uses the existing box-component input contract without replacing a hollow
section by a solid box inertia. Junction trimming and fittings are not included.
"""
import copy
import numpy as np
from scripts import mass_properties as mp


def parts(member,template,density=2700.):
    a=mp.array(member['start_m'],(3,));b=mp.array(member['end_m'],(3,));length=mp.positive_mass(float(np.linalg.norm(b-a)))
    width=mp.positive_mass(member['outer_width_m']);wall=mp.positive_mass(member['wall_m']);rho=mp.positive_mass(density)
    if wall>=width/2:raise ValueError('Hollow positive inner section required')
    axis=(b-a)/length;reference=np.eye(3)[np.argmin(abs(axis))];second=np.cross(reference,axis);second/=np.linalg.norm(second)
    if 'cross_axis_m' in member:
        second=mp.array(member['cross_axis_m'],(3,))
        if abs(second@axis)>1e-12 or abs(np.linalg.norm(second)-1)>1e-12:raise ValueError('Unit perpendicular tube cross-axis required')
    rotation=np.column_stack((axis,second,np.cross(axis,second)));mp.rotation_matrix(rotation);center=(a+b)/2
    rows=[]
    for name,offset,dim in [('top',[0,0,(width-wall)/2],[length,width,wall]),('bottom',[0,0,-(width-wall)/2],[length,width,wall]),
                            ('left',[0,(width-wall)/2,0],[length,wall,width-2*wall]),('right',[0,-(width-wall)/2,0],[length,wall,width-2*wall])]:
        row=copy.deepcopy(template);row.update(name='mount_'+member['name']+'_'+name,group='mount_structure',owner='equipment',
            mass_kg=float(rho*np.prod(dim)),center_m=(center+rotation@offset).tolist(),dimensions_m=dim,rotation=rotation.tolist(),
            shape='uniform_box_proxy',mass_basis='ideal-untrimmed-tube-wall-geometry',price=None,price_status='unquoted',
            source='One of four nonoverlapping walls of an assumed-density square tube; no end trim, joint, eye or fitting included')
        rows.append(row)
    if abs(sum(x['mass_kg'] for x in rows)-member['mass_kg'])>1e-10:raise ValueError('Structural member and owned material mass disagree')
    return rows

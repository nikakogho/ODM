"""Explicit four-bar open frame replacing the same-mass occupied-box proxy.

Uniform rectangular aluminium bars are a geometry/mass candidate, not a load
rating. Joints, fasteners, load introduction and guards still need qualification.
"""
import copy,math


def apply(config,density=2700.):
    c=copy.deepcopy(config)
    if not math.isfinite(density) or density<=0:raise ValueError('Positive material density required')
    rows=c['package']['components'];found=[r for r in rows if r['name']=='frame_guards']
    if len(found)!=1:raise ValueError('Exactly one original frame proxy required')
    old=found[0];W,H,D=old['dimensions_m'];mass=old['mass_kg'];area=mass/(density*H)
    if old['rotation']!=[[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]]:raise ValueError('Assembly-aligned frame candidate required')
    if not 0<area<W*D:raise ValueError('Allocated mass leaves no rectangular aperture')
    b=((W+D)-math.sqrt((W+D)**2-4*area))/4
    if not 0<2*b<min(W,D):raise ValueError('Admissible open-frame bar width required')
    x,y,z=old['center_m'];pieces=[]
    for name,center,dims in [
        ('left',[x-(W-b)/2,y,z],[b,H,D]),('right',[x+(W-b)/2,y,z],[b,H,D]),
        ('front',[x,y,z+(D-b)/2],[W-2*b,H,b]),('back',[x,y,z-(D-b)/2],[W-2*b,H,b])]:
        row=copy.deepcopy(old);row.update(name='frame_bar_'+name,center_m=center,dimensions_m=dims,
            mass_kg=density*math.prod(dims),mass_basis='geometry',
            source=f'Open rectangular frame candidate: uniform bars at assumed density {density:g} kg/m3; joints, guards and strength unqualified')
        pieces.append(row)
    # Tiny rounding differences are tolerated in checks, not repaired by hidden mass.
    c['package']['components']=[r for r in rows if r['name']!='frame_guards']+pieces
    return c,dict(bar_width_m=b,aperture_m=[W-2*b,D-2*b],density_kg_m3=density,
        original_mass_kg=mass,derived_mass_kg=sum(r['mass_kg'] for r in pieces),
        limitations=['Open geometry only, not structural adequacy','Original frame/guards allocation is fully used by bars; actual joints and guards require additional explicit inventory'])

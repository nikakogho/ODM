"""Stationary driven-guide constraint between straight taut ALE spans.

Prescribed reference feed, required reaction/power outputs. No friction law,
rotor, bend compliance, or physical actuator feasibility is implied.
"""
from . import stage12a3_ale_cable as a
from . import stage12a3_transport as p


def boundary(material,interior,*,normal,w):
    """Choose incoming characteristic so physical cut speed v+w*lambda=0."""
    if type(normal) is not int or normal not in (-1,1): raise a.EnergyError('normal must be -1 or +1')
    w=a.finite(w,'material feed rate'); c=material.c
    if abs(w)>=.9*c: raise a.EnergyError('guide benchmark requires subcritical feed |w| < 0.9c')
    if len(interior)!=2: raise a.EnergyError('stretch/velocity pair required')
    stretch=a.finite(interior[0],'stretch',positive=True); v=a.finite(interior[1],'velocity')
    if stretch<1: raise a.EnergyError('slack outside guide benchmark')
    outgoing=v-normal*c*(stretch-1)
    l=(c-normal*outgoing)/(c+normal*w); v=-w*l
    if l<1: raise a.EnergyError('guide constraint would create slack')
    return l,v


def unit(value):
    v=p.p.vector(value,'direction')
    if abs(p.norm(v)-1)>1e-12: raise a.EnergyError('unit direction required')
    return v


def step(material,left,right,*,dt,new_cut,inlet_direction=(1.,0.,0.),outlet_direction=(0.,1.,0.)):
    dt=a.finite(dt,'dt',positive=True); cut=a.finite(new_cut,'cut')
    if left.b!=right.a or not left.a<cut<right.b: raise a.EnergyError('invalid finite shared cut')
    if abs(left.positions[-1])>1e-9 or abs(right.left_position)>1e-9: raise a.EnergyError('guide must be at local zero on both spans')
    di=unit(inlet_direction); do=unit(outlet_direction)
    w=(cut-left.b)/dt
    il=(left.stretches[-1],left.velocities[-1]); ir=(right.stretches[0],right.velocities[0])
    gl=boundary(material,il,normal=1,w=w); gr=boundary(material,ir,normal=-1,w=w)
    fl=a.face(material,il,gl,w); fr=a.face(material,gr,ir,w)
    ol=(left.stretches[0],-left.velocities[0]); oright=(right.stretches[-1],-right.velocities[-1])
    new_l,ll=a.step(material,left,dt=dt,new_a=left.a,new_b=cut,left_boundary=ol,right_boundary=gl)
    new_r,rr=a.step(material,right,dt=dt,new_a=cut,new_b=right.b,left_boundary=gr,right_boundary=oright)
    # Interface forces include transported momentum, not tension alone.
    guide_force=p.add(p.scale(di,-fl['momentum_flux']),p.scale(do,fr['momentum_flux']))
    guide_power=-fl['energy_flux']+fr['energy_flux']
    ext_l=a.face(material,ol,(left.stretches[0],left.velocities[0]),0)
    ext_r=a.face(material,(right.stretches[-1],right.velocities[-1]),oright,0)
    outer_force=p.add(p.scale(di,ext_l['momentum_flux']),p.scale(do,-ext_r['momentum_flux']))
    outer_power=ext_l['energy_flux']-ext_r['energy_flux']
    before_l=left.inventory(material); before_r=right.inventory(material)
    after_l=new_l.inventory(material); after_r=new_r.inventory(material)
    dp=p.add(p.scale(di,after_l['momentum']-before_l['momentum']),p.scale(do,after_r['momentum']-before_r['momentum']))
    residual=p.sub(dp,p.scale(p.add(guide_force,outer_force),dt))
    energy_change=after_l['energy']+after_r['energy']-before_l['energy']-before_r['energy']
    return new_l,new_r,{'guide_force_on_cable':guide_force,'reaction_on_guide':p.scale(guide_force,-1),
        'required_guide_power':guide_power,'outer_power':outer_power,'external_work':dt*(guide_power+outer_power),
        'momentum_residual':p.norm(residual),'energy_change':energy_change,
        'numerical_energy_defect':ll['numerical_energy_defect']+rr['numerical_energy_defect'],
        'maximum_guide_speed_residual':max(abs(fl['velocity']+w*fl['stretch']),abs(fr['velocity']+w*fr['stretch'])),
        'guide_position_error':max(abs(new_l.positions[-1]),abs(new_r.left_position)),
        'left_tension':material.ea*(fl['stretch']-1),'right_tension':material.ea*(fr['stretch']-1),
        'passive_guide_feasibility_verified':False,'timeline_enabled':False}

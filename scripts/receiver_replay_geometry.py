"""Read-only geometry from actual receiver/person states, not character animation."""
import numpy as np
from scripts import carrier_material_port as carrier,articulated_body as body


def brake_phase(row):
    modes=row.get('modes')
    if not isinstance(modes,(list,tuple)) or len(modes)!=2 or any(type(x) is not int for x in modes) or modes[0]!=0 or modes[1] not in (-1,0,1,2):
        raise ValueError('Explicit recorded clutch/brake modes required')
    return 'Brake response delay; zero capacity' if modes[1]==2 else 'Brake applying; motor still powered'


def frame(model,state,time,phase):
    y=np.asarray(state,dtype=float);base=model.base;n=base.drive_size;p=base.person.size;m=base.drive.mechanical
    if y.shape!=(model.size,) or not np.all(np.isfinite(y)) or type(time) not in (int,float) or not np.isfinite(time) or time<0:raise ValueError('Complete finite recorded state and clock required')
    if base.routed_straps or base.contacts:raise ValueError('This replay exporter does not yet draw routed straps or contact surfaces')
    carrier.validate(m.carrier,y[:9],y[9:18]);body.validate(base.person,y[n:n+p],y[n+p:n+2*p])
    rotation=carrier.frames(m.carrier,y[:9])[0];outlet=y[:3]+rotation@np.asarray(m.carrier.outlet)
    cable=np.vstack([outlet,outlet+y[6]/m.cells*np.cumsum(y[24:24+3*m.cells].reshape(m.cells,3),axis=0)])
    if np.max(abs(cable[-1]-y[18:21]))>1e-7:raise ValueError('Cable reconstruction must close on the actual terminal')
    frames=body.frames(base.person,y[n:n+p]);segments=[]
    for segment,(r,omega,center,velocity) in zip(base.person.segments,frames):
        segments.append(dict(center=center.tolist(),axes=r.T.tolist(),mass_kg=segment.mass))
    straps=[]
    for strap in base.straps:
        r,_,center,_=frames[strap.segment]
        straps.append(dict(equipment=(y[:3]+rotation@np.asarray(strap.chassis_point)).tolist(),person=(center+r@np.asarray(strap.body_point)).tolist(),rest_m=strap.rest))
    return dict(time=float(time),phase=phase,equipment=y[:3].tolist(),equipment_axes=rotation.T.tolist(),outlet=outlet.tolist(),drum_center=(y[:3]+rotation@np.asarray(m.carrier.drum_center)).tolist(),drum_axis=(rotation@np.asarray(m.carrier.axis)).tolist(),drum_radius_m=float(carrier.geometry(m.carrier,y[6])[0]),cable=cable.tolist(),terminal=y[18:21].tolist(),receiver_anchor=list(model.anchor),segments=segments,straps=straps,current_A=float(y[n-12]),person_speed_m_s=float(np.linalg.norm(y[n+p:n+p+3])),equipment_speed_m_s=float(np.linalg.norm(y[9:12])),paid_m=float(y[6]))

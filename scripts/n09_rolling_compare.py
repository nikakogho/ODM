"""Source-bound endpoint and guide-port refinement check for rolling probes.

Re-evaluates full force vectors, not only the saved force magnitudes. This is
not a nodal-velocity, hardware-rating, launch, or whole-mission qualification.
"""
import copy
from dataclasses import asdict,replace
import numpy as np
from scripts import n04_model as a,n09_mesh_contract as mesh,n09_rolling_guide as rolling
from work.n09_route_development import rolling_probe as probe


def history(row):
    if not all(row.get(k) for k in ('completed','passed','sources_unchanged')):raise ValueError('Complete conservative source-frozen runs required')
    if row['sources']!=probe.sources():raise ValueError('Exact source required for force-vector reconstruction')
    times=np.array([s['time_s'] for s in row['frames']])
    if len(times)<2 or not np.all(np.isfinite(times)) or times[0]!=0 or np.any(np.diff(times)<=0) or abs(times[-1]-row['duration_s'])>1e-12:raise ValueError('Complete ordered timeline required')
    c=copy.deepcopy(row['input']);p=mesh.outlet_refined(row['local_cells'],row['free_cells'],.15,.3,19.9)
    # Permit exactly this predeclared refinement family, not arbitrary routing changes.
    from scripts.artifact_json import normalize
    if normalize(c['cable']['partition'])!=normalize(asdict(p)) or c['cable']['cells']!=p.cells:raise ValueError('Declared outlet-refinement family required')
    m,env,_,_=a.build(c);mm=m.mechanical
    env=replace(env,base=replace(env.base,springs=(),dissipation=replace(env.base.dissipation,strain_viscosity=20.)))
    if normalize(asdict(m))!=normalize(row['model']) or normalize(asdict(env))!=normalize(row['environment']):raise ValueError('Retained model and environment must match fixture inputs')
    values=[]
    for frame in row['frames']:
        q=np.asarray(frame['q']);v=np.asarray(frame['v']);a.w.validate(mm,q,v)
        _,_,_,info=rolling.evaluate(mm,q,v,env.guide,row['quadrature_order'])
        hook=7+3*(mm.cells-1)
        values.append(dict(position=q[hook:hook+3],velocity=v[hook:hook+3],force=info['owner_reaction_N'],
            angle=q[mm.guide_index],surface_speed=v[mm.guide_index]*env.guide.outer_radius,
            material_length=q[6],material_speed=v[6],heat=frame['environment_heat_J']))
    c['cable'].pop('cells');c['cable'].pop('partition');c['rolling_guide'].pop('quadrature_order')
    return times,c,values


def compare(first,second):
    ta,ca,va=history(first);tb,cb,vb=history(second)
    if ca!=cb or first['sources']!=second['sources'] or not np.array_equal(ta,tb):raise ValueError('Identical physical case, sources and output clock required')
    errors={}
    for key,gate,vector in [('position',.002,True),('velocity',.005,True),('force',2.,True),('angle',.005,False),('surface_speed',.005,False),('material_length',.002,False),('material_speed',.005,False)]:
        x=np.array([v[key] for v in va]);y=np.array([v[key] for v in vb])
        if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):raise ValueError('Finite histories required')
        delta=np.linalg.norm(x-y,axis=1) if vector else abs(x-y)
        scale=np.maximum(np.linalg.norm(x,axis=1),np.linalg.norm(y,axis=1)) if vector else np.maximum(abs(x),abs(y))
        allowed=gate+.005*scale if key=='force' else np.full(len(x),gate)
        errors[key]=dict(maximum=float(max(delta)),maximum_budget_ratio=float(max(delta/allowed)),passed=bool(np.all(delta<=allowed)))
    peak=abs(first['peaks']['guide_load_N']-second['peaks']['guide_load_N']);limit=2.+.005*max(first['peaks']['guide_load_N'],second['peaks']['guide_load_N'])
    errors['peak_guide_load_N']=dict(maximum=peak,maximum_budget_ratio=peak/limit,passed=peak<=limit)
    return dict(passed=all(v['passed'] for v in errors.values()),errors=errors,
        scope='Rolling-guide decision-output comparison only; full vectors reconstructed from retained states; no historical nodal or mission qualification')

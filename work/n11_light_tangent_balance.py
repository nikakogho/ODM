"""Self-consistent static tangent/COM correction, still a frozen-guide reduction.

The finite guide is placed geometrically, its owned mass moves, and the
outgoing force line passes through that new whole-package COM. Retension
the unchanged eight straps once at this posture; no feedback retensioning.
"""
import argparse,copy,hashlib,json,math
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scripts import artifact_json
from work import n11_light_route_screen as route,n11_light_suspension as design


def solve(c,detail,minimum_tension_N=25.):
    if not np.isfinite(minimum_tension_N) or not 0.<=minimum_tension_N<=100.:raise ValueError('Bounded finite design pretension required')
    b0=np.array(c['cable']['direction']);basis=np.linalg.qr(np.column_stack((b0,np.eye(3))))[0][:,1:]
    def direction(z):
        b=b0+basis@z;return b/np.linalg.norm(b)
    def residual(z):
        _,p=route.finite_geometry(c,direction(z),detail)
        return np.cross(p['exit']-p['relocated_com'],p['outgoing'])
    fit=least_squares(residual,np.zeros(2),bounds=(-.3,.3),gtol=1e-13,xtol=1e-13,ftol=1e-13,max_nfev=40)
    b=direction(fit.x);changed,p=route.finite_geometry(c,b,detail);check=route.reconstruct(c,b,detail)
    changed['outlet_assembly_m']=p['exit'].tolist();changed['gravity_m_s2']=(-9.81*b).tolist();changed['cable']['direction']=b.tolist()
    mass=p['payload_mass_kg'];cable=changed['cable']
    cable['initial_stretch']=1+(mass+.5*cable['density_kg_m']*cable['initial_length_m'])*9.81/cable['ea_N']
    body=np.array(c['person']['center_assembly_m']);human=[(c['person']['mass_kg'],body)]+[(q['mass_kg'],np.array(q['center_m'])) for q in changed['package']['components'] if q['owner']=='person_harness']
    humanmass=sum(m for m,p in human);com=sum(m*p for m,p in human)/humanmass;branches=[];columns=[];weights=[];EA=100000.
    for strap in c['straps']:
        eye=np.array(strap['chassis_assembly_m']);anchor=body+strap['person_local_m'];u=eye-anchor;length=np.linalg.norm(u);u/=length
        branches.append(dict(eye=eye,anchor=anchor,length_m=length));columns.append(tuple(np.r_[u,np.cross(anchor-com,u)]));weights.append(EA/length)
    tensions=None;error=None
    target=np.r_[humanmass*9.81*b,np.zeros(3)];matrix=np.array(columns).T
    try:
        allocation=design.minimum_energy_nonnegative_wrench_solution(tuple(columns),tuple(weights),tuple(target-matrix@np.full(8,minimum_tension_N)))
        total=np.array(allocation['tensions_n'])+minimum_tension_N
        tensions=dict(tensions_n=total,residual_6d_norm=float(np.linalg.norm(matrix@total-target)),
            minimum_design_tension_N=minimum_tension_N,residual_allocation=allocation,
            interpretation='Rest lengths set once to realize this bounded-preload wrench; no active strap controller')
    except design.Stage09B1Error as e:error=str(e)
    if tensions is not None:
        for strap,branch,T in zip(changed['straps'],branches,tensions['tensions_n']):
            rest=float(branch['length_m']/(1+T/EA));strap.update(rest_m=rest,stiffness_N_m=EA/rest);branch['tension_N']=float(T)
    changed['provenance']['geometry']+='; finite-guide tangent and yaw-owned mass used for static posture; yaw then frozen, detailed contact NOT dynamically integrated'
    changed['package']['limitations'].append('Static tangent reduction freezes guide yaw/spin; omitted moving internal rope and contact must be joined explicitly')
    design.heavy.refresh(changed)
    body_margins=[];changed_hits=[];names=set(detail['swivel']['components'])
    for part in changed['package']['components']:
        if part['owner']!='equipment' or part['group']=='pneumatic_gas':continue
        margin=design.separation(body,np.eye(3),np.array(c['person']['dimensions_m'])/2,np.array(part['center_m']),np.array(part['rotation']),np.array(part['dimensions_m'])/2)
        body_margins.append(dict(component=part['name'],margin_m=margin))
        if part['name'] not in names:continue
        for j,branch in enumerate(branches):
            hit=design.geometry.segment_box(branch['anchor'],branch['eye'],part['center_m'],part['rotation'],np.array(part['dimensions_m'])/2,inflation=.005)
            if hit and hit['interior']:changed_hits.append(dict(component=part['name'],strap=j))
        for tube in changed['package']['components']:
            if not tube['name'].startswith('mount_light_'):continue
            if route.swivel.overlap(dict(center=part['center_m'],rotation=part['rotation'],half=np.array(part['dimensions_m'])/2),
                dict(center=tube['center_m'],rotation=tube['rotation'],half=np.array(tube['dimensions_m'])/2)):
                changed_hits.append(dict(component=part['name'],tube=tube['name']))
    checks=dict(nonlinear_converged=bool(fit.success),external_moment=check['external_moment_norm_Nm']<1e-6,
        forward_short_wrap=check['short_forward_wrap'],rope_and_housing_clear=not check['clearance_hits'] and not check['housing_hits'],
        changed_components_clear=not changed_hits,body_margin=min(row['margin_m'] for row in body_margins)>=.03,
        wrench_solution=tensions is not None and tensions['residual_6d_norm']<1e-7,positive_straps=tensions is not None and min(tensions['tensions_n'])>1.,
        branch_load_screen=tensions is not None and max(tensions['tensions_n'])<1000.)
    result=dict(scope=__doc__,checks=checks,passed=all(checks.values()),route=check,branches=branches,solution=tensions,wrench_error=error,
        body_margins=body_margins,changed_component_hits=changed_hits,
        direction_change_deg=math.degrees(math.acos(float(np.clip(b@b0,-1,1)))),tilt_from_upright_deg=math.degrees(math.acos(float(b[1]))),
        fixed_coordinates=[7,8,9],swivel_frozen=True,actual_guide_contact_qualified=False,full_mission_qualified=False,hardware_qualified=False)
    if result['passed']:
        a=design.a;m,e,s,info=a.build(changed,backend='reference');n=m.mechanical.size
        M,_,G,free,target=a.h.system(m,s.drive,e,());C=np.column_stack((G[:,1],np.eye(n)[:,[7,8,9]]));R=np.linalg.solve(M,C)
        loads=np.linalg.solve(C.T@R,np.r_[target[1],np.zeros(3)]-C.T@free);acc=free+R@loads;ids=[*range(6),*range(n-8,n-2)]
        checks.update(actual_reduced_balance=max(abs(acc[ids]))<1e-6,ideal_brake_capacity=abs(loads[0])<145.)
        result.update(model_report=info,brake_reaction_Nm=loads[0],body_acceleration=acc[ids],passed=all(checks.values()))
    return changed,result


def run(source,output):
    if output.exists():raise ValueError('Fresh correction required')
    paths=(source/'input.json',route.DETAIL,Path(__file__),Path(route.__file__),Path(design.__file__),Path(design.heavy.__file__))
    before={**design.manifest(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    c=json.loads((source/'input.json').read_bytes());changed,result=solve(c,json.loads(route.DETAIL.read_bytes()))
    after={**design.manifest(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    if before!=after:raise RuntimeError('Source changed during correction')
    result.update(source_manifest=before,sources_unchanged=True)
    output.mkdir(parents=True)
    for name,doc in [('input',changed),('summary',result)]:(output/(name+'.json')).write_text(artifact_json.dumps(doc),encoding='utf-8')
    print({k:result[k] for k in ('passed','checks','direction_change_deg','tilt_from_upright_deg','wrench_error')},flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.output)

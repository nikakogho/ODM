"""Deformed centreline / rigid-envelope screen, with explicit joint exclusions."""
import copy
import numpy as np
from work import n11_coupled_static as coupled
from scripts import n11_geometry_screen as boxes,n11_segment_clearance as segments
from work.n11_body_package_screen import separation


def body_hit(anchor,eye,body,R,half):
    # Exact surface attachments can land a few ulps inside after a rigid
    # transform. Snap only that floating-point uncertainty, not a fit margin.
    a=np.asarray(R).T@(np.asarray(anchor)-body);b=np.asarray(R).T@(np.asarray(eye)-body)
    tolerance=32*np.finfo(float).eps*max(1.,float(np.max(abs(a))),float(np.max(half)))
    face=abs(abs(a)-half)<=tolerance;a[face]=np.sign(a[face])*half[face]
    return boxes.segment_box(a,b,np.zeros(3),np.eye(3),half)


def inspect(m,state):
    s=state;u=np.array(s['u']);R=np.array(s['person_rotation']);body=m.humancom+s['translation']+R@(np.array(m.c['person']['center_assembly_m'])-m.humancom)
    half=np.array(m.c['person']['dimensions_m'])/2;parts=[];hits=[];margins=[]
    E=np.array(m.detail['swivel']['pivot_assembly_m']);C=np.array(m.detail['rolling_guide']['center_assembly_m']);a=np.array(m.detail['swivel']['axis_assembly']);N=np.array(m.detail['guide_rotor']['axis_assembly'])
    Q0=coupled.route.swivel.align(E,C,N,a,m.b0)['rotation'];Q=s['guide_pose']['rotation']@Q0.T
    for old in m.c['package']['components']:
        if old['owner']!='equipment' or old['name'].startswith(('mount_light_','light_')) or old['group']=='pneumatic_gas':continue
        p=copy.deepcopy(old)
        if p['name'] in m.detail['swivel']['components']:
            p['center_m']=E+Q@(np.array(p['center_m'])-E);p['rotation']=Q@np.array(p['rotation'])
        parts.append(p);margins.append(dict(component=p['name'],margin_m=separation(body,R,half,np.array(p['center_m']),np.array(p['rotation']),np.array(p['dimensions_m'])/2)))
    def segment(name,p,q,r,allowed=(),body_check=True):
        for part in parts:
            if part['name'] in allowed:continue
            hit=boxes.segment_box(p,q,part['center_m'],part['rotation'],np.array(part['dimensions_m'])/2,inflation=r)
            if hit and hit['interior']:hits.append(dict(path=name,component=part['name']))
        if body_check:
            hit=boxes.segment_box(p,q,body,R,half,inflation=r)
            if hit and hit['interior']:hits.append(dict(path=name,component='body'))
    curves=[]
    for member in m.members:
        p,q=m.nodes[[member['i'],member['j']]];du=u[member['ids']];L=member['length'];T=member['T']
        def point(z):return (1-z)*p+z*q+coupled.shape_matrix(z*L,L,T)@du
        z=np.linspace(0,1,17);curve=np.array([point(t) for t in z])
        # Exact cubic interpolation coefficients bound each chord deviation:
        # max |f''| * dz^2 / 8, with vector endpoint-norm convexity.
        coeff=np.linalg.solve(np.vander([0.,1/3,2/3,1.],4,increasing=True),np.array([point(t) for t in [0.,1/3,2/3,1.]]))
        bound=max(np.linalg.norm(2*coeff[2]),np.linalg.norm(2*coeff[2]+6*coeff[3]))/8/16**2
        radius=member['spec']['outer_width_m']/np.sqrt(2)+bound
        side='left' if '_left_' in member['spec']['name'] else 'right';face='front' if '_front' in member['spec']['name'] else 'back'
        allowed=(f'frame_bar_{side}',f'frame_bar_{face}') if member['i'] in m.roots or member['j'] in m.roots else ()
        for p,q in zip(curve[:-1],curve[1:]):segment(member['spec']['name'],p,q,radius,allowed)
        curves.append(dict(name=member['spec']['name'],points=curve,radius_m=radius,nodes=(member['i'],member['j'])))
    for j,(anchor,eye) in enumerate(zip(s['anchors'],s['eyes'])):
        segment('strap_'+str(j),anchor,eye,.005,body_check=False)
        h=body_hit(anchor,eye,body,R,half)
        if h and h['interior']:hits.append(dict(path='strap_'+str(j),component='body'))
        for curve in curves:
            if m.eye_ids[j] in curve['nodes']:continue
            if min(segments.closest(anchor,eye,p,q)['distance_m'] for p,q in zip(curve['points'][:-1],curve['points'][1:]))<.005+curve['radius_m']:
                hits.append(dict(path='strap_'+str(j),component=curve['name']))
    for j,first in enumerate(curves):
        for second in curves[j+1:]:
            if set(first['nodes'])&set(second['nodes']):continue
            if min(segments.closest(p,q,r,t)['distance_m'] for p,q in zip(first['points'][:-1],first['points'][1:]) for r,t in zip(second['points'][:-1],second['points'][1:]))<first['radius_m']+second['radius_m']:
                hits.append(dict(path=first['name'],component=second['name']))
    for j,(a,b) in enumerate(zip(s['anchors'],s['eyes'])):
        for k in range(j+1,len(s['eyes'])):
            if m.eye_ids[j]==m.eye_ids[k]:continue
            if segments.closest(a,b,s['anchors'][k],s['eyes'][k])['distance_m']<.01:hits.append(dict(path='strap_'+str(j),component='strap_'+str(k)))
    unique=[dict(path=a,component=b) for a,b in sorted(set((h['path'],h['component']) for h in hits))]
    return dict(body_center=body,body_rotation=R,curves=curves,body_margins=margins,hits=unique,
        passed=not unique and min(p['margin_m'] for p in margins)>=.03,
        continuous_curve_bound=True,actual_joint_geometry_qualified=False,
        exclusions=['Incident member/strap point connections need solid joint geometry',
            'Root member versus named existing frame bars is an intended interface, not rated clearance',
            'Strap centreline only at body surface attachments; no anatomical fit/pressure qualification',
            'Cable route contact and moving guide still require their independent N09 integration'])

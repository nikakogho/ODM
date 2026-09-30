"""Geometric patch and mirror audit of saved supported off-axis equilibria.

No contact stiffness measurement, dynamic retention, guide hardware rating or
full equilibrium stability claim. Keeping force balance separate from available
brake capacity prevents an inadmissible held solution becoming a design pass.
"""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
from scripts import artifact_json,n09_rolling_guide as guide
from scripts.variational_dissipation import quadrature_rule
from work import n09_branch_matrix_probe as loader


def contact_patch(delta,axis,g,rope_radius):
    depth,normal,patch=guide.surface(delta,axis,g,rope_radius)
    if depth<=0:return depth,normal,patch
    # At an arc/rim endpoint both primitives have the SAME nearest point.
    # argmin's primitive index is a rounding-dependent tie, not physical
    # groove-vs-rim evidence. Classify the shared footprint explicitly.
    nearest=np.asarray(delta)+(depth-rope_radius)*normal;z=float(nearest@axis)
    rho=float(np.linalg.norm(nearest-z*axis));opening=np.sqrt(g.groove_minor_radius**2-(g.groove_major_radius-g.outer_radius)**2)
    if abs(rho-g.outer_radius)<=1e-10:
        if abs(abs(z)-opening)<=1e-10:patch=5 if z>=0 else 6
        elif abs(abs(z)-g.half_width)<=1e-10:patch=7 if z>=0 else 8
    return depth,normal,patch


def metrics(m,e,row):
    mm=m.mechanical;q=np.asarray(row['q']);R,_=loader.cp.a.w.rotation(q[3:6]);axis=R@np.asarray(mm.guide_axis)
    center=q[:3]+R@(np.asarray(e.guide.center)+np.asarray(mm.carriage_slope)*(q[6]-mm.carriage_reference_length))
    points=loader.cp.a.w.kinematics(mm,q)[3];nodes,weights=quadrature_rule(e.order);counts=[0]*9;loads=np.zeros(9)
    axial=[]
    for i in range(mm.cells):
        h=loader.cp.a.w.reference_element(mm,q[6],i)[0]
        for node,weight in zip(nodes,weights):
            z=(node+1)/2;p=(1-z)*points[i]+z*points[i+1];delta=p-center
            depth,normal,patch=contact_patch(delta,axis,e.guide,mm.diameter/2)
            if depth>0:
                counts[patch]+=1;loads[patch]+=e.guide.stiffness*depth*h*weight/2;axial.append(float(delta@axis))
    return dict(patch_sample_counts=counts,patch_integrated_normal_load_N=loads,
        maximum_active_axial_offset_m=max(map(abs,axial),default=0.),has_guide_contact=any(counts),groove_only=bool(counts[0] and not any(counts[1:])),
        guide_center=center,guide_axis=axis,rope_points=points,
        held_solution_admissible=bool(row['converged'] and row['within_brake_capacity']))


def mirror(first,second):
    axis=np.asarray(first['guide_axis']);H=np.eye(3)-2*np.outer(axis,axis)
    A=np.asarray(first['rope_points'])-first['guide_center'];B=np.asarray(second['rope_points'])-second['guide_center']
    error=float(np.max(np.linalg.norm(A@H.T-B,axis=1)))
    return dict(maximum_rope_position_error_m=error,gate_m=.002,passed=error<=.002)


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--fixture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh off-axis audit required')
    saved=json.loads(args.input.read_text());old,m,e,_,_=loader.load(args.fixture)
    if not saved['sources_unchanged'] or saved['protocol']['input_sha256']!=hashlib.sha256(args.fixture.read_bytes()).hexdigest():raise ValueError('Source-bound exact static fixture required')
    if saved['protocol']['sources']!=loader.cp.a.source_manifest():raise ValueError('Unchanged physical source required')
    rows=[];byangle={}
    for row in saved['rows']:
        value=metrics(m,e,row);byangle[row['angle_deg']]=value
        rows.append(dict(angle_deg=row['angle_deg'],converged=row['converged'],brake_reaction_Nm=row['brake_reaction_Nm'],
            **{k:v for k,v in value.items() if k not in ('rope_points','guide_center','guide_axis')}))
    mirrors={str(angle):mirror(value,byangle[-angle]) for angle,value in byangle.items() if angle>0 and -angle in byangle}
    complete=[r['angle_deg'] for r in saved['rows']]==saved['protocol']['angles_deg']
    result=dict(scope=__doc__,rows=rows,mirror_pairs=mirrors,complete_requested_angle_list=complete,
        all_requested_static_holds_pass=complete and all(r['held_solution_admissible'] for r in rows),
        patch_names=['groove interior','positive rim','negative rim','positive side face','negative side face',
            'positive groove/rim corner','negative groove/rim corner','positive rim/side corner','negative rim/side corner'],
        input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),fixture_sha256=hashlib.sha256(args.fixture.read_bytes()).hexdigest(),
        sources=loader.cp.a.source_manifest(),script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        dynamic_retention_qualified=False,hardware_qualified=False)
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(artifact_json.dumps({k:result[k] for k in ('rows','mirror_pairs')}),flush=True)


if __name__=='__main__':main()

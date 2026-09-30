"""Catalogue-bounded hollow pivot geometry and static load screen, not dynamics.

Radial supports are ideal and axially floating. A separate single-direction
thrust bearing carries the aligned axial load. The housing is a conservative
solid OBB envelope, not a completed seat/shoulder/fastener design.
"""
from pathlib import Path
import argparse,hashlib,json,math,time
import numpy as np
from scripts import artifact_json,n09_single_layer_route as route,n09_direct_exit_route as direct
from work import n09_swivel_geometry as swivel,n09_swivel_layout_screen as layout,n09_swivel_travel_screen as travel
from work.n09_swivel_bearing_screen import reactions


RADIAL=dict(designation='Schaeffler NA4905-XL',bore_m=.025,outer_m=.042,width_m=.017,mass_kg=.09,C0_N=31500.,source='https://medias-at.schaeffler.com/en/p/pdf/382401?timezone=UTC&unit=Metric')
THRUST=dict(designation='NSK 51105',bore_m=.025,outer_m=.042,width_m=.011,mass_kg=.056,C0_N=37000.,source='https://www.nsk.com/my-en/engineering/51105-apn.html')


def dimensions(near,spacing):
    if not math.isfinite(near+spacing) or near<.012 or spacing<.020:raise ValueError('Separated positive bearing seats required')
    # Place thrust behind far radial, with 2 mm gap and 3 mm rear allowance.
    front=near-RADIAL['width_m']/2-.003
    rear=near+spacing+RADIAL['width_m']/2+.002+THRUST['width_m']+.003
    return dict(front_distance_m=front,rear_distance_m=rear,length_m=rear-front,
                housing_outer_m=.050,housing_inner_m=.042,shaft_outer_m=.025,rope_bore_m=.010)


def load_screen(near,spacing):
    rows=[];d=dimensions(near,spacing);D=d['shaft_outer_m'];b=d['rope_bore_m']
    A=math.pi*(D*D-b*b)/4;I=math.pi*(D**4-b**4)/64
    for tension in (1700.,3500.,5000.):
        for angle in (80.,90.,100.):
            r=reactions(tension,.0285,math.radians(angle),near,spacing)
            ratio=RADIAL['C0_N']/max(abs(r['near_radial_N']),abs(r['far_radial_N']))
            axial=THRUST['C0_N']/r['thrust_N']
            stress=(r['external_moment_Nm']+near*r['external_radial_N'])*D/2/I+abs(r['external_axial_N'])/A
            rows.append(dict(tension_N=tension,turn_deg=angle,**r,radial_ratio=ratio,axial_ratio=axial,passes_declared_ratio_two=min(ratio,axial)>=2.,nominal_shaft_stress_Pa=stress))
    # Shaft includes the projecting neck from entry to rear, not just bearing span.
    shaft=A*d['rear_distance_m']*7850.
    housing=math.pi*(d['housing_outer_m']**2-d['housing_inner_m']**2)/4*d['length_m']*2700.
    mass=2*RADIAL['mass_kg']+THRUST['mass_kg']+shaft+housing
    return dict(rows=rows,all_load_points_pass=all(r['passes_declared_ratio_two'] for r in rows),
        subtotal_kg=mass,shaft_kg=shaft,uniform_housing_kg=housing,
        min_radial_ratio=min(r['radial_ratio'] for r in rows),max_nominal_shaft_stress_Pa=max(r['nominal_shaft_stress_Pa'] for r in rows))


def pivot_box(c,near,spacing):
    g=direct.geometry(route.Route(),8.);a=np.asarray(g['incoming_direction']);n=np.asarray(c['guide_rotor']['axis_assembly']);C=np.asarray(c['rolling_guide']['center_assembly_m'])
    E=C-g['bend_radius_m']*np.cross(n,a);d=dimensions(near,spacing)
    R=np.column_stack((a,n,np.cross(a,n)))
    return dict(center=E-(d['front_distance_m']+d['rear_distance_m'])/2*a,rotation=R,
        half=np.array([d['length_m'],d['housing_outer_m'],d['housing_outer_m']])/2)


def inspect(c,near,spacing,angles):
    box=pivot_box(c,near,spacing);fixed=[];guide=[]
    for other in c['package']['components']:
        if other['owner']!='equipment' or other['name']=='left_guide_block':continue
        if swivel.overlap(box,dict(center=other['center_m'],rotation=other['rotation'],half=np.asarray(other['dimensions_m'])/2)):fixed.append(other['name'])
    body=next(r for r in c['package']['components'] if r['name']=='left_guide_block')
    for state in layout.inspect(c,angles):
        moving=dict(center=state['center'],rotation=state['rotation']@np.asarray(body['rotation']),half=np.asarray(body['dimensions_m'])/2)
        if swivel.overlap(box,moving):guide.append(state['angle_deg'])
    return dict(fixed_hits=fixed,guide_box_hit_angles=guide)


def main():
    p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    c=json.loads(args.fixture.read_text())['input'];began=time.perf_counter();rows=[]
    lengths=(.6,1.,4.,8.,12.,16.);angles=list(range(-60,61,5))
    # Only layouts that survived the preceding full-range guide-box screen.
    configs={(out,side,L):layout.candidate(travel.geometry_at(c,L),out,side) for out in (.04,.06) for side in (.05,.075) for L in lengths}
    for near in (.012,.04,.06):
        for spacing in (.04,.06,.08):
            load=load_screen(near,spacing)
            for out in (.04,.06):
                for side in (.05,.075):
                    if time.perf_counter()-began>120:raise RuntimeError('Bounded pivot geometry review exceeded')
                    checks=[dict(free_span_m=L,**inspect(configs[(out,side,L)],near,spacing,angles)) for L in lengths]
                    clear=not any(r['fixed_hits'] or r['guide_box_hit_angles'] for r in checks)
                    rows.append(dict(near_m=near,spacing_m=spacing,outward_m=out,side_m=side,dimensions=dimensions(near,spacing),load=load,checks=checks,
                        sampled_envelopes_clear=clear,candidate_survives_partial_screen=clear and load['all_load_points_pass']))
    result=dict(scope=__doc__,radial=RADIAL,thrust=THRUST,rows=rows,wall_s=time.perf_counter()-began,
        protocol=dict(static_rating_ratio=2.,lengths_m=lengths,angles_deg=angles,budget_s=120.,force_points_N=[1700,3500,5000],
            thresholds_are_screening_hypotheses_not_certification=True),
        survivors=[{k:r[k] for k in ('near_m','spacing_m','outward_m','side_m')} for r in rows if r['candidate_survives_partial_screen']],
        missing=['shoulders and fits','axial separation details','keeper and connecting bracket','carriage load path','belt alignment','oscillatory friction and fretting','fatigue and allowable shaft stress','dynamics and mass ownership'],
        complete_mass_known=False,dynamics_qualified=False,fixture_sha256=hashlib.sha256(args.fixture.read_bytes()).hexdigest(),
        sources={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in (Path(__file__),Path(swivel.__file__),Path(layout.__file__),Path(travel.__file__),Path('work/n09_swivel_bearing_screen.py'))})
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps(dict(survivors=result['survivors'],cases=len(rows),wall_s=result['wall_s'])))


if __name__=='__main__':main()

"""Conditional aligned swivel load path with separate radial/thrust bearings.

Static force/moment and catalogue-class screen only. No contact life,
oscillatory fretting, fit/preload, shoulder, thread, keeper or human-use claim.
"""
from pathlib import Path
import argparse,hashlib,math
import numpy as np
from scripts import artifact_json


SOURCES={
    'radial':'https://www.nsk.com/eu-it/engineering/6305cm-apn.html',
    'thrust':'https://www.nsk.com/my-en/engineering/51105-apn.html'}


def reactions(tension,bend_radius,turn,near,spacing):
    if any(not math.isfinite(x) for x in (tension,bend_radius,turn,near,spacing)) or min(tension,bend_radius,near,spacing)<=0 or not 0<turn<math.pi:raise ValueError('Finite positive bounded aligned geometry')
    radial=tension*math.sin(turn);axial=tension*(math.cos(turn)-1);moment=tension*bend_radius*(1-math.cos(turn))
    far=(moment+near*radial)/spacing;close=-radial-far
    return dict(external_radial_N=radial,external_axial_N=axial,external_moment_Nm=moment,
        near_radial_N=close,far_radial_N=far,thrust_N=-axial,
        force_residual_N=close+far+radial,moment_residual_Nm=-near*close-(near+spacing)*far+moment)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh bearing screen required')
    # Declared input hypotheses; 5000 N is a stress coordinate, not a newly
    # asserted mission limit. Dynamic mission loads remain to be established.
    rows=[];radius=.0285;near=.012;spacing=.08;radial_rating=11200.;thrust_rating=37000.;factor=2.
    outer=.025;inner=.010;length=.125;steel=7850.;housing_outer=.070;housing_inner=.062;aluminum=2700.
    area=math.pi*(outer**2-inner**2)/4;I=math.pi*(outer**4-inner**4)/64
    for tension in (1700.,3500.,5000.):
        for angle in (80.,90.,100.):
            r=reactions(tension,radius,math.radians(angle),near,spacing);radial=max(abs(r['near_radial_N']),abs(r['far_radial_N']))
            bending=r['external_moment_Nm']+near*r['external_radial_N'];stress=abs(bending)*outer/2/I+abs(r['external_axial_N'])/area
            rows.append(dict(tension_N=tension,turn_deg=angle,**r,radial_static_rating_ratio=radial_rating/radial,
                thrust_static_rating_ratio=thrust_rating/abs(r['thrust_N']),
                bearing_screen_passed=radial_rating>=factor*radial and thrust_rating>=factor*abs(r['thrust_N']),
                nominal_unnotched_shaft_normal_stress_Pa=stress,shaft_strength_qualified=False))
    shaft_mass=area*length*steel;housing_mass=math.pi*(housing_outer**2-housing_inner**2)/4*length*aluminum
    result=dict(scope=__doc__,rows=rows,source_urls=SOURCES,checked_date='2026-09-30',
        radial_bearing=dict(designation='NSK 6305CM catalogue comparator',count=2,bore_m=.025,outer_m=.062,width_m=.017,mass_each_kg=.235,C0_N=radial_rating),
        thrust_bearing=dict(designation='NSK 51105 catalogue comparator',count=1,bore_m=.025,outer_m=.042,width_m=.011,mass_each_kg=.056,C0_N=thrust_rating),
        protocol=dict(static_rating_ratio_hypothesis=factor,near_distance_m=near,bearing_spacing_m=spacing,
            radial_axial_load_separation='Ideal radial supports float axially; separate thrust bearing carries the one-direction aligned axial force. Requires actual fits/shoulders and load-path verification.',
            stress='Uniform hollow section, nominal axial plus bending stress only. No material selection, allowable, fatigue or stress-concentration pass.'),
        preliminary_subassembly_mass_kg=dict(two_radial_bearings=.470,one_thrust_bearing=.056,uniform_hollow_steel_shaft=shaft_mass,
            uniform_aluminum_housing=housing_mass,total=.526+shaft_mass+housing_mass),
        mass_excludes=['shaft shoulders/retention','housing seats/end plates/fasteners','guide bracket','keeper','lubricant/seals','carriage connection'],
        dimensions=dict(shaft_outer_m=outer,rope_bore_m=inner,shaft_length_m=length,housing_outer_m=housing_outer,housing_inner_m=housing_inner),
        complete_clearance_qualified=False,dynamics_qualified=False,price=None,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps(dict(mass=result['preliminary_subassembly_mass_kg'],rows=rows)))


if __name__=='__main__':main()

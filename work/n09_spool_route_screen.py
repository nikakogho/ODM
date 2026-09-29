"""Bound the omitted fixed-fairlead span before claiming a physical route."""
from pathlib import Path
from dataclasses import asdict
import hashlib,unittest
import numpy as np
from scripts import n04_model as a,n09_spool_route as route,artifact_json


def main():
    out=Path('work/n09-spool-route-screen-v1')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir();source={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,route.__file__)}
    with (out/'tests.log').open('w',encoding='utf-8') as log:
        test=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_n09_spool_route'))
    if not test.wasSuccessful():raise RuntimeError('Geometry regression failed')
    c=a.reference();m,_,_,report=a.build(c);d=c['package']['drum'];center=np.array(next(x for x in c['package']['components'] if x['name']=='left_drum')['center_m']);axis=np.array(d['shaft_axis'])
    # Domain covers 4--19.7 m of rope outside the idealized store. Radius is
    # currently the annular reduction. Discrete layers remain separately open.
    radii=np.array([a.d.ports.radius(m.mechanical,L) for L in np.linspace(4.,19.7,65)])
    axials=np.linspace(-(d['width_m']-d['rope_diameter_m'])/2,(d['width_m']-d['rope_diameter_m'])/2,65)
    T=(report['total_mass_kg']+.392)*9.81;cases=[]
    for name,guide in [('current',c['outlet_assembly_m']),*[('centered-'+str(lead),center+np.array([0.,0.,lead])) for lead in (.1,.3,.6,2.4)]]:
        result=route.sweep(center,axis,radii,axials,guide,T)
        cases.append(dict(name=name,guide_m=list(guide),**result))
    # A moving guide can keep the incoming fleet small, but it must carry the
    # transverse load from the downstream route. Never erase this force/work.
    follow=[];pitch=.0055;incoming_radial=.15;fixed=center+np.array([0.,.08,.40])
    for r in (min(radii),max(radii)):
        for x in axials:
            guide=center+np.array([0.,x,.15]);t=route.tangent(center,axis,r,x,guide)
            downstream=(fixed-guide)/np.linalg.norm(fixed-guide);F=route.reaction(t,T,downstream)
            for line_speed in (.5,17.):
                # Interior helical traverse estimate ONLY. Does not define a
                # physical end reversal, layer crossover or drive transmission.
                speed=pitch*line_speed/(2*np.pi*r)
                follow.append(dict(radius_m=r,axial_m=x,line_speed_m_s=line_speed,
                    guide_force_N=F.tolist(),guide_axial_force_N=float(F@axis),
                    guide_axial_speed_estimate_m_s=speed,absolute_axial_power_estimate_W=abs(F@axis)*speed))
    result=dict(scope=__doc__,sources=source,tests=test.testsRun,config=c,physical_sources=a.source_manifest(),
        tension_N=T,radii_m=[min(radii),max(radii)],axial_range_m=[min(axials),max(axials)],fixed_cases=cases,
        moving_guide=dict(rows=follow,max_axial_force_N=max(abs(x['guide_axial_force_N']) for x in follow),
            max_interior_launch_traverse_speed_m_s=max(x['guide_axial_speed_estimate_m_s'] for x in follow),
            max_interior_launch_abs_power_W=max(x['absolute_axial_power_estimate_W'] for x in follow),
            qualified=False,reason='No reversal/crossover, drive, mass, clearance or dynamic work integration'),
        hardware_qualified=False,source_guidance=dict(
            fleet='https://liftingsolutions.ingersollrand.com/en/resources/winch-selection-support/fleet-angle-calculations/',
            levelwind='https://lebus-germany.com/en/quality-products/'),
        notes=['Fleet guidance is product/rope-specific, not a universal synthetic-rope qualification',
            'Zero-fleet torque discrepancy is not an endpoint load error bound',
            'Maximum tension and launch speed combined here are a conservative joint sizing scenario, not a measured or simulated coincident peak'])
    result['sources_unchanged']=source=={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in source}
    (out/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print([(x['name'],x['max_abs_fleet_deg'],x['max_zero_fleet_torque_overestimate_Nm'],x['span_range_m']) for x in cases],flush=True)
    print({k:v for k,v in result['moving_guide'].items() if k!='rows'},flush=True)


if __name__=='__main__':main()

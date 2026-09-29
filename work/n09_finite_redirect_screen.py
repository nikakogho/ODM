from pathlib import Path
from dataclasses import asdict
import hashlib
import numpy as np
from scripts import n09_finite_redirect as f,n09_single_layer_route as single,artifact_json


def main():
    out=Path('work/n09-finite-redirect-screen-v1')
    if out.exists():raise ValueError('Fresh output required')
    route=single.Route();rows=[]
    for S in np.linspace(2.,18.,321):
        row=f.winding(route,S,tension=1630.);work=f.work_check(route,S,tension=1630.)
        rows.append(dict(**row,work=work))
    centers=np.array([r['center'] for r in rows]);axes=np.array([r['axis'] for r in rows]);offset=centers-np.array([r['vertex'] for r in rows])
    variation=np.ptp(centers,axis=0);changes=np.degrees(np.arccos(np.clip(axes@axes[0],-1.,1.)))
    report=dict(scope=f.__doc__,route=asdict(route),rope_centerline_bend_radius_m=.0285,tension_N=1630.,rows=rows,
        external_length_range_m=[min(r['external_m'] for r in rows),max(r['external_m'] for r in rows)],
        center_axiswise_travel_m=variation,center_offset_range_m=[offset.min(axis=0),offset.max(axis=0)],
        axis_turn_from_first_max_deg=float(max(changes)),
        maximum_work_residual_Nm=max(abs(r['work']['virtual_work_residual_Nm']) for r in rows),
        effective_radius_range_m=[min(r['work']['effective_radius_m'] for r in rows),max(r['work']['effective_radius_m'] for r in rows)],
        straight_rail_fixed_axis_qualified=False,physical_route_qualified=False,
        decision='The exact point-route fillet needs non-axial centre motion and swivelling. Do not implement it as an axial-only fixed-axis carriage. Realize those motions or redesign routing.',
        sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),Path(f.__file__),Path(single.__file__)]})
    out.mkdir();(out/'summary.json').write_text(artifact_json.dumps(report));print({k:v for k,v in report.items() if k not in ('rows','sources')})


if __name__=='__main__':main()

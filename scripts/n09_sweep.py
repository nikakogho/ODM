"""Bounded explicit moving-cable investigation manifest, reusing compilation."""
import argparse,json,time
from pathlib import Path
from scripts import n09_transport as t,artifact_json


def run(output,kind,cells,viscosities,jacobian_steps,duration=.2,tolerance=1e-8,maximum_step=.001,budget=600.):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);source=t.sources();rows=[];start=time.perf_counter()
    for n in cells:
        for eta in viscosities:
            for jac in jacobian_steps:
                name=f'n{n}-eta{eta:g}-jac{jac:g}';r=t.run(kind,n,duration=duration,tolerance=tolerance,maximum_step=maximum_step,budget=budget,viscosity=eta,jacobian_step=jac)
                (output/(name+'.json')).write_text(json.dumps(artifact_json.normalize(r),separators=(',',':'),allow_nan=False),encoding='utf-8')
                brief={k:v for k,v in r.items() if k not in ('samples','last_accepted','config','model','package','sources')};brief['name']=name;rows.append(brief);print(brief,flush=True)
                report=dict(cases=rows,sources=source,sources_unchanged=source==t.sources(),wall_s=time.perf_counter()-start,scope='Explicit N09 investigation cases; incompletes retained, no blanket qualification')
                (output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--kind',choices=t.KINDS,required=True)
    p.add_argument('--cells',type=int,nargs='+',required=True);p.add_argument('--viscosities',type=float,nargs='+',default=[0.]);p.add_argument('--jacobian-steps',type=float,nargs='+',default=[1e-6]);p.add_argument('--duration',type=float,default=.2)
    p.add_argument('--tolerance',type=float,default=1e-8);p.add_argument('--maximum-step',type=float,default=.001);p.add_argument('--budget',type=float,default=600.);a=p.parse_args()
    run(a.output,a.kind,a.cells,a.viscosities,a.jacobian_steps,a.duration,a.tolerance,a.maximum_step,a.budget)

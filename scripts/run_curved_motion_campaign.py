import argparse,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.curved_motion_campaign import curved_fixture,integrate,slack_sweep
from scripts.run_selected_regression import sources


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);before=sources();cases=[]
    for n in (8,16):
        for fraction,tol in ((.4,1e-7),(.2,1e-8)):
            m,y,drive,forces=curved_fixture(n)
            step=fraction*(y[6]/n)/np.sqrt(m.material.ea/m.material.density)
            result=integrate(m,y,drive,forces,.03,float(step),tol)
            result.update(cells=n,acoustic_step_fraction=fraction)
            name=f'motion-{n}-{fraction}.json';(a.output/name).write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
            cases.append(dict(file=name,**{k:v for k,v in result.items() if k not in ('samples','accepted')}))
            print({k:result[k] for k in ('cells','completed','passed','accepted_end_s','refusal','wall_s')},flush=True)
    slack=slack_sweep();(a.output/'slack.json').write_text(json.dumps(slack,indent=2,allow_nan=False),encoding='utf-8')
    report=dict(cases=cases,slack_sweep_expectations_met=slack['sweep_expectations_met'],slack_transition_qualified=False,
        sources_unchanged=before==sources(),source_manifest=before,
        scope='30 ms curved cable/carrier/reel prescribed-support campaign, not the coupled person mission. Per-case gates are not refinement or entropy stability qualification. Refusals retained.')
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in report.items() if k not in ('cases','source_manifest')})

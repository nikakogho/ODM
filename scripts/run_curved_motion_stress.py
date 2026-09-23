import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.curved_motion_campaign import curved_fixture,integrate
from scripts.compare_curved_motion_campaign import compare
from scripts.run_selected_regression import sources


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--campaign',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--cases',nargs='+',choices=('tenfold-wave','alternating-cells','in-plane-wave'),default=['tenfold-wave','alternating-cells'])
    p.add_argument('--wall-budget',type=float,default=120.);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    files=sorted(a.campaign.glob('*.json'))
    def snapshot():return {**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    before=snapshot();a.output.mkdir(parents=True)
    read=lambda name:json.loads((a.campaign/name).read_text())
    comparisons={f'temporal-{n}':compare(read(f'motion-{n}-0.4.json'),read(f'motion-{n}-0.2.json')) for n in (8,16)}
    comparisons['spatial-8-16']=compare(read('motion-8-0.2.json'),read('motion-16-0.2.json'),True)
    (a.output/'comparisons.json').write_text(json.dumps(comparisons,indent=2,allow_nan=False),encoding='utf-8')
    print(comparisons,flush=True)
    cases=[]
    for name in a.cases:
        duration=.3 if name=='tenfold-wave' else .03
        m,y,drive,forces=curved_fixture(8)
        if name=='tenfold-wave':y[14+3*m.cells:]*=10
        elif name=='alternating-cells':y[14+3*m.cells:]=(1e-3*(-1.)**np.arange(m.cells)[:,None]*np.array([1.,0.,-1.])/np.sqrt(2)).ravel()
        else:y[14+3*m.cells:]=(1e-3*np.sin(np.pi*(np.arange(m.cells)+.5)/m.cells)[:,None]*np.array([0.,1.,0.])).ravel()
        step=.4*(y[6]/m.cells)/np.sqrt(m.material.ea/m.material.density)
        result=integrate(m,y,drive,forces,duration,float(step),1e-8,wall_budget=a.wall_budget)
        (a.output/f'{name}.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
        cases.append(dict(name=name,**{k:v for k,v in result.items() if k not in ('accepted','samples')}))
        print({k:cases[-1][k] for k in ('name','completed','passed','refusal','wall_s')},flush=True)
    result=dict(cases=cases,comparisons=comparisons,sources_unchanged=before==snapshot(),source_manifest=before,
        scope='Bounded explicit stability stress samples. Not entropy, slack-transition, coupled-person or hardware qualification.')
    (a.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')

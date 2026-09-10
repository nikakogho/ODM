"""Exploratory launch decision test of closed mass interface; not a release."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from work.r09_closed_reel_independent import *

parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--cells',type=int,nargs='+',default=[2,4,8,16]);parser.add_argument('--dt',type=float,default=2e-5)
parser.add_argument('--cfl',type=float,default=.09)
args=parser.parse_args()
if args.output.exists():parser.error('Refusing overwrite')
if not 0<args.cfl<.1:parser.error('Courant fraction outside experiment bound')
files=[*Path('work').glob('r09_closed_reel_*.py'),Path(__file__)]
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files};rows=[]
def launch(m,y):
    x=y[2+3*m.cells-3]
    return (350./.45*max(0.,.45-(x-.1)),0.,0.)
for cells in args.cells:
    m=Model(cells=cells,ea=6000.);y=initial(m,length=.1);clock=0.;peak=error=0.;e0=evaluate(m,y)[1]['accounted'];count=0;frames=[];start=time.perf_counter()
    while clock<.6-1e-12:
        dt=min(args.dt,args.cfl*(y[0]/cells)/(np.sqrt(m.ea/m.density)+abs(y[1])),.6-clock)
        y=step(m,y,dt,hook_force=launch);clock+=dt;count+=1
        row=evaluate(m,y)[1];error=max(error,abs(row['accounted']-e0))
        full=expand(m,y);p=full[2:2+3*(cells+1)].reshape(-1,3)
        tension=m.ea*np.maximum(0.,np.linalg.norm(np.diff(p,axis=0),axis=1)/(y[0]/cells)-1)
        peak=max(peak,float(max(tension)))
        if count%100==0:frames.append(dict(time=clock,hook_x=float(p[-1,0]),paid=float(y[0]),peak_tension=float(max(tension))))
    row=dict(cells=cells,dt_cap=args.dt,courant_fraction=args.cfl,steps=count,elapsed_s=time.perf_counter()-start,peak_tension_n=peak,
             maximum_energy_error_j=float(error),final=y.tolist(),frames=frames)
    rows.append(row);print(json.dumps({k:v for k,v in row.items() if k not in ('final','frames')}),flush=True)
args.output.parent.mkdir(exist_ok=True,parents=True)
args.output.write_text(json.dumps(dict(rows=rows,source_manifest=before,sources_unchanged=before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
                                      scope='Exploratory fixed-outlet launch, no capture/drive/body integration',promoted=False),indent=2))

"""Source-bound compiled/reference comparison and finer launch experiments."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from work import r09_compiled as fast
from work import r09_closed_reel_independent as reference
from simulation.scripts.run_regression import manifest

parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--cells',nargs='+',type=int,default=[16,32]);parser.add_argument('--dt',type=float,default=5e-6)
parser.add_argument('--cfl',type=float,default=.045);parser.add_argument('--compare',type=Path)
args=parser.parse_args()
if args.output.exists():parser.error('Refusing overwrite')
if not 0<args.cfl<.1 or not args.dt>0 or any(not 2<=n<=512 for n in args.cells):parser.error('Invalid solver inputs')
def sources():return dict(repository=manifest(),experiments={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('work').glob('*.py')})
before=sources();rows=[];oracle=json.loads(args.compare.read_text()) if args.compare else None
for cells in args.cells:
    m=reference.Model(cells=cells,ea=6000.);a=fast.parameters(m);y=np.concatenate((np.zeros(6),reference.initial(m,length=.1)))
    # Warm compilation separately from steady-state runtime measurement.
    fast.launch_run(a,y.copy(),1e-7,args.dt,args.cfl)
    start=time.perf_counter();final,count,error,peak,frames=fast.launch_run(a,y,.6,args.dt,args.cfl);elapsed=time.perf_counter()-start
    row=dict(cells=cells,dt_cap=args.dt,courant_fraction=args.cfl,steps=count,elapsed_s=elapsed,
             final=final[6:].tolist(),maximum_energy_error_j=error,peak_tension_n=peak,frames=frames.tolist())
    if oracle:
        other=next(v for v in oracle['rows'] if v['cells']==cells)
        if other['dt_cap']!=args.dt or other.get('courant_fraction',.09)!=args.cfl:raise ValueError('Different reference timestep policy')
        delta=float(np.max(np.abs(final[6:]-np.asarray(other['final']))));peak_delta=abs(peak-other['peak_tension_n'])
        row.update(reference_state_maximum_difference=delta,reference_peak_difference_n=peak_delta,
                   speedup_excluding_jit=other['elapsed_s']/elapsed,reference_pass=delta<1e-6 and peak_delta<1e-5)
    rows.append(row);print(json.dumps({k:v for k,v in row.items() if k not in ('frames','final')}),flush=True)
report=dict(rows=rows,source_manifest=before,sources_unchanged=before==sources(),promoted=False,
            reference_sha256=hashlib.sha256(args.compare.read_bytes()).hexdigest() if args.compare else None)
args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2,allow_nan=False))
raise SystemExit(0 if report['sources_unchanged'] and all(v.get('reference_pass',True) for v in rows) else 1)

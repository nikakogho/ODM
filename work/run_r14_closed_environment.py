"""Source-frozen closed-material fixture campaign; no physical acceptance."""
import argparse,hashlib,json,time
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from work import r14_closed_environment as w
from simulation.src.odm_sim.r30_winding_inputs import reference
from simulation.scripts.run_regression import manifest

p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
p.add_argument('--duration',type=float,default=8.);p.add_argument('--dt',type=float,default=.0001)
p.add_argument('--cells',type=int,default=16);p.add_argument('--cfl',type=float,default=.045);a=p.parse_args()
if a.output.exists():p.error('Refusing overwrite')
def sources():return dict(repository=manifest(),work={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('work').glob('*.py')})
before=sources();a.output.mkdir(parents=True);start=time.perf_counter()
m=w.drive.Model(w.drive.mechanical.Model(cells=a.cells,ea=6000.),w.drive.electrical.from_inputs(reference()),'compiled')
e=w.Environment();s=w.initial(e,m);energy=w.accounted(e,m,s);frames=[];steps=0;peak=0.;error=0.;quiet=None;hold=None
while s.drive.time<a.duration:
    y=np.asarray(s.drive.mechanical);pos,vel=w.endpoints(m,y)
    nodes=np.vstack((y[:3],y[8:8+3*a.cells].reshape(-1,3)))
    tension=m.mechanical.ea*max(0.,np.linalg.norm(nodes[-1]-nodes[-2])/(y[6]/a.cells)-1.)
    active=s.captured and s.drive.time>s.capture_time+.05
    request=float(np.clip(-100.-200.*y[7],-250.,250.)) if active else 0.
    capacity=min(10.,100.*max(0.,s.drive.time-(s.capture_time or s.drive.time)-.05)) if active else 0.
    if active and abs(tension-100.)<2. and abs(y[7])<.01 and abs(vel[0])<.01:
        if quiet is None:quiet=s.drive.time
        if s.drive.time-quiet>=.1 and hold is None:hold=s.drive.time
    else:quiet=None
    brake=0. if hold is None else min(10.,10.*(s.drive.time-hold)/.03)
    dt=float(min(a.dt,a.cfl*(y[6]/a.cells)/(np.sqrt(m.mechanical.ea/m.mechanical.density)+abs(y[7])),a.duration-s.drive.time))
    s=w.step(e,m,s,dt,capacity=capacity,request=request,brake=brake)
    steps+=1;peak=max(peak,tension);error=max(error,abs(w.accounted(e,m,s)-energy))
    if not frames or s.drive.time-frames[-1]['time']>=.01 or s.drive.time>=a.duration:
        frames.append(dict(time=s.drive.time,paid=s.drive.mechanical[6],speed=s.drive.mechanical[7],hook_x=float(pos[0]),carrier_x=float(y[0]),tension=tension,current=s.drive.electrical[0],captured=s.captured,brake=brake,energy_error=w.accounted(e,m,s)-energy))
report=dict(source_manifest=before,sources_unchanged=before==sources(),duration=a.duration,dt_cap=a.dt,cfl=a.cfl,cells=a.cells,steps=steps,wall_seconds=time.perf_counter()-start,
            peak_tension=peak,max_energy_error=error,capture_time=s.capture_time,hold_time=hold,frames=frames,final_state=vars(s.drive),scope='Unpromoted straight supported fixture; not full body or physical acceptance')
(a.output/'summary.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k not in ('source_manifest','frames','final_state')})

"""Continue an exact source-bound material fixture checkpoint, without resets."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from work.material_runtime import contract,controller
w=contract.world


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restart',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--until',type=float,required=True)
    parser.add_argument('--cfl',type=float,default=.045)
    parser.add_argument('--dt-cap',type=float,default=.0001)
    parser.add_argument('--distance-error',type=float,default=0.)
    parser.add_argument('--isolate-at',type=float,default=None)
    a=parser.parse_args()
    if a.output.exists():parser.error('Refusing overwrite')
    raw=a.restart.read_bytes();inputs,e,m,cp,s,cs=contract.loads(raw)
    if not s.drive.time<a.until or not 0<a.cfl<=.045 or not 0<a.dt_cap<=.0001:parser.error('Explicit forward interval and bounded numerical settings required')
    if a.isolate_at is not None and a.isolate_at<s.drive.time:parser.error('Isolation must not precede restart')
    a.output.mkdir(parents=True);start=time.perf_counter();source=contract.source_digest()
    energy=w.accounted(e,m,s);maximum_error=0.;frames=[];steps=0;n=m.mechanical.cells
    report=dict(source_sha256=source,restart_sha256=hashlib.sha256(raw).hexdigest(),
                runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                start_time=s.drive.time,until=a.until,cfl=a.cfl,dt_cap=a.dt_cap,distance_error=a.distance_error,
                isolate_at=a.isolate_at,energy_reference=energy,energy_scope='Incremental discrepancy from saved restart, not reset physical ledgers')
    def frame(brake):
        y=np.asarray(s.drive.mechanical);nodes=np.vstack((y[:3],y[8:8+3*n].reshape(n,3)))
        tension=m.mechanical.ea*max(0.,np.linalg.norm(nodes[-1]-nodes[-2])/(y[6]/n)-1.)
        return dict(time=s.drive.time,paid=float(y[6]),speed=float(y[7]),hook_x=float(nodes[-1,0]),carrier_x=float(y[0]),
                    tension=float(tension),current=s.drive.electrical[0],captured=s.captured,brake=brake,
                    energy_error=w.accounted(e,m,s)-energy,nodes=nodes.tolist())
    frames.append(frame(0.))
    try:
        while s.drive.time<a.until:
            if steps%1000==0 and time.perf_counter()-start>600:raise TimeoutError('Ten-minute case budget')
            y=np.asarray(s.drive.mechanical);pos,vel=w.endpoints(m,y);r=float(w.drive.mobility(m,y)['radius'])
            cs,u=controller.update(cp,cs,time=s.drive.time,capture_time=s.capture_time,tension=frame(0.)['tension'],
                payout_speed=float(y[7]),hook_speed=float(np.linalg.norm(vel)),gear_line_speed=s.drive.gear_omega*r,
                radius=r,remaining_distance=float(e.receiver_x-pos[0]+a.distance_error))
            h=y[6]/n
            dt=float(min(a.dt_cap,a.cfl*h/(np.sqrt(m.mechanical.ea/m.mechanical.density)+abs(y[7])),a.until-s.drive.time,
                         w.drive.contact_step_limit(m,y),w.drive.viscosity_step_limit(m,y)))
            if m.self_contact is not None:dt=min(dt,float(.1*np.sqrt(m.mechanical.density/m.self_contact.stiffness)),.1*m.mechanical.density/(m.self_contact.damping+1e-30))
            if m.air is not None:dt=min(dt,w.drive.air.step_limit(m.mechanical,m.air,y))
            isolated=a.isolate_at is not None and s.drive.time>=a.isolate_at
            if a.isolate_at is not None and s.drive.time<a.isolate_at:dt=min(dt,a.isolate_at-s.drive.time)
            s=w.step(e,m,s,float(dt),**u,isolated=isolated);steps+=1
            maximum_error=max(maximum_error,abs(w.accounted(e,m,s)-energy))
            if s.drive.time-frames[-1]['time']>=.01 or s.drive.time>=a.until:frames.append(frame(u['brake']))
        report['completed']=True
    except Exception:
        report.update(completed=False,error=traceback.format_exc())
    report.update(final_time=s.drive.time,steps=steps,wall_seconds=time.perf_counter()-start,max_energy_error=maximum_error,
                  sources_unchanged=source==contract.source_digest(),controller_state=vars(cs),frames=frames,
                  final_state=vars(s.drive),scope='Unpromoted supported translating fixture')
    (a.output/'restart.json').write_bytes(contract.dumps(inputs,s,cs))
    (a.output/'summary.json').write_text(json.dumps(report,indent=2))
    print({k:v for k,v in report.items() if k not in ('frames','final_state')})
    return 0 if report['completed'] and report['sources_unchanged'] else 1


if __name__=='__main__':raise SystemExit(main())

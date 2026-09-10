"""Continue an exact source-bound material fixture checkpoint, without resets."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback
from dataclasses import replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from work.material_runtime import contract,controller
from scripts import material_protocol
w=contract.world


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restart',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--until',type=float,required=True)
    parser.add_argument('--cfl',type=float,default=None)
    parser.add_argument('--dt-cap',type=float,default=None)
    parser.add_argument('--distance-error',type=float,default=None)
    parser.add_argument('--isolate-at',type=float,default=None)
    parser.add_argument('--brake-fault-at',type=float,default=None)
    parser.add_argument('--brake-fault-capacity',type=float,default=None)
    a=parser.parse_args()
    if a.output.exists():parser.error('Refusing overwrite')
    raw=a.restart.read_bytes()
    if 'protocol_schema' in json.loads(raw):
        inputs,e,m,cp,s,cs,protocol,energy=material_protocol.loads(raw)
    else:
        inputs,e,m,cp,s,cs=contract.loads(raw);protocol=material_protocol.Protocol();energy=float(w.accounted(e,m,s))
    protocol=replace(protocol,**{k:getattr(a,k) for k in vars(protocol) if getattr(a,k) is not None})
    if not s.drive.time<a.until:parser.error('Explicit forward interval required')
    a.output.mkdir(parents=True);start=time.perf_counter();source=contract.source_digest()
    runner_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    maximum_error=0.;frames=[];steps=0;n=m.mechanical.cells;hold_tensions=[];hold_speed=0.
    report=dict(source_sha256=source,restart_sha256=hashlib.sha256(raw).hexdigest(),
                runner_sha256=runner_hash,protocol=vars(protocol),
                start_time=s.drive.time,until=a.until,energy_reference=energy,energy_scope='Retained continuation reference; physical ledgers never reset')
    def tension(y):return float(m.mechanical.ea*max(0.,np.linalg.norm(y[8+3*(n-1):8+3*n]-y[8+3*(n-2):8+3*(n-1)])/(y[6]/n)-1.))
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
            cs,u=controller.update(cp,cs,time=s.drive.time,capture_time=s.capture_time,tension=tension(y),
                payout_speed=float(y[7]),hook_speed=float(np.linalg.norm(vel)),gear_line_speed=s.drive.gear_omega*r,
                radius=r,remaining_distance=float(e.receiver_x-pos[0]+protocol.distance_error))
            h=y[6]/n
            dt=float(min(protocol.dt_cap,protocol.cfl*h/(np.sqrt(m.mechanical.ea/m.mechanical.density)+abs(y[7])),a.until-s.drive.time,
                         w.drive.contact_step_limit(m,y),w.drive.viscosity_step_limit(m,y)))
            if m.self_contact is not None:dt=min(dt,float(.1*np.sqrt(m.mechanical.density/m.self_contact.stiffness)),.1*m.mechanical.density/(m.self_contact.damping+1e-30))
            if m.air is not None:dt=min(dt,w.drive.air.step_limit(m.mechanical,m.air,y))
            dt=protocol.event_limit(s.drive.time,dt);u=protocol.controls(s.drive.time,u)
            s=w.step(e,m,s,float(dt),**u);steps+=1
            if cs.hold_time is not None and s.drive.time>=cs.hold_time+cp.hold_ramp:
                z=np.asarray(s.drive.mechanical);value=tension(z)
                if not hold_tensions:hold_tensions=[value,value]
                else:hold_tensions=[min(hold_tensions[0],value),max(hold_tensions[1],value)]
                hold_speed=max(hold_speed,abs(z[7]))
            maximum_error=max(maximum_error,abs(w.accounted(e,m,s)-energy))
            if s.drive.time-frames[-1]['time']>=.01 or s.drive.time>=a.until:frames.append(frame(u['brake']))
        report['completed']=True
    except Exception:
        report.update(completed=False,error=traceback.format_exc())
    report.update(final_time=s.drive.time,steps=steps,wall_seconds=time.perf_counter()-start,max_energy_error=maximum_error,
                  sources_unchanged=source==contract.source_digest() and runner_hash==hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),controller_state=vars(cs),frames=frames,
                  every_step_hold_tension_range=hold_tensions,every_step_hold_max_payout_speed=hold_speed,
                  final_state=vars(s.drive),scope='Unpromoted supported translating fixture')
    (a.output/'restart.json').write_bytes(contract.dumps(inputs,s,cs))
    (a.output/'continuation.json').write_bytes(material_protocol.dumps(inputs,s,cs,protocol,energy))
    (a.output/'summary.json').write_text(json.dumps(report,indent=2))
    print({k:v for k,v in report.items() if k not in ('frames','final_state')})
    return 0 if report['completed'] and report['sources_unchanged'] else 1


if __name__=='__main__':raise SystemExit(main())

"""Source-frozen closed-material fixture campaign; no physical acceptance."""
import argparse,hashlib,json,time,traceback
from dataclasses import replace
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from work import r14_closed_environment as w
from work.material_runtime import controller,contract
from simulation.src.odm_sim.r30_winding_inputs import reference
from simulation.scripts.run_regression import manifest

p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
p.add_argument('--duration',type=float,default=8.);p.add_argument('--dt',type=float,default=.0001)
p.add_argument('--cells',type=int,default=16);p.add_argument('--cfl',type=float,default=.045)
p.add_argument('--contact',action='store_true');p.add_argument('--arch',type=float,default=0.)
p.add_argument('--viscosity',type=float,default=0.);p.add_argument('--contact-order',type=int,default=4)
p.add_argument('--hard-contact',action='store_true')
p.add_argument('--contact-stiffness',type=float,default=100000.);p.add_argument('--contact-damping',type=float,default=10.)
p.add_argument('--capture-arrest',action='store_true');p.add_argument('--capture-brake-capacity',type=float,default=10.)
p.add_argument('--air-drag',action='store_true');p.add_argument('--air-cd',type=float,default=1.2)
p.add_argument('--approach-governor',action='store_true');p.add_argument('--distance-error',type=float,default=0.)
p.add_argument('--transport',choices=('upwind','centered','energy_centered'),default='upwind');a=p.parse_args()
if a.output.exists():p.error('Refusing overwrite')
def sources():return dict(repository=manifest(),work={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('work').rglob('*.py')})
before=sources();a.output.mkdir(parents=True);start=time.perf_counter()
m=w.drive.Model(w.drive.mechanical.Model(cells=a.cells,ea=6000.,transport=a.transport,viscosity=a.viscosity),w.drive.electrical.from_inputs(reference()),'compiled')
if a.contact:m=replace(m,self_contact=w.drive.contact_join.contact.Model(order=a.contact_order,stiffness=a.contact_stiffness,damping=a.contact_damping))
if a.hard_contact:m=replace(m,hard_contact=True)
if a.air_drag:m=replace(m,air=w.drive.air.Air(normal_coefficient=a.air_cd))
e=w.Environment();s=w.initial(e,m)
control_parameters=controller.Parameters(arrest_enabled=a.capture_arrest,arrest_capacity=a.capture_brake_capacity,approach_enabled=a.approach_governor)
control_state=controller.State()
input_document=contract.inputs(e,m,control_parameters,'Provisional numerical supported fixture, SI units; no measured hardware qualification')
if a.arch:
    y=np.array(s.drive.mechanical);y[8:8+3*a.cells].reshape(a.cells,3)[:,1]=a.arch*np.sin(np.linspace(0.,np.pi,a.cells+1)[1:])
    s=replace(s,drive=replace(s.drive,mechanical=tuple(map(float,y))))
energy=w.accounted(e,m,s);frames=[];steps=0;peak=0.;error=0.;quiet=None;hold=None;minimum_separation=m.mechanical.diameter;arrest_release=None
def failure(kind,value,tb):
    (a.output/'failure.json').write_text(json.dumps(dict(error=''.join(traceback.format_exception(kind,value,tb)),steps=steps,state=vars(s.drive),world_state=dict(captured=s.captured,capture_time=s.capture_time,capture_point=s.capture_point,missed=s.missed),source_manifest=before,sources_unchanged=before==sources(),frames=frames),indent=2))
    sys.__excepthook__(kind,value,tb)
    (a.output/'restart.json').write_bytes(contract.dumps(input_document,s,control_state))
sys.excepthook=failure
while s.drive.time<a.duration:
    if steps%1000==0 and time.perf_counter()-start>600.:raise TimeoutError('Ten-minute individual-case investigation budget reached')
    y=np.asarray(s.drive.mechanical);pos,vel=w.endpoints(m,y)
    nodes=np.vstack((y[:3],y[8:8+3*a.cells].reshape(-1,3)))
    tension=m.mechanical.ea*max(0.,np.linalg.norm(nodes[-1]-nodes[-2])/(y[6]/a.cells)-1.)
    radius=w.drive.mobility(m,y)['radius']
    control_state,command=controller.update(control_parameters,control_state,time=s.drive.time,capture_time=s.capture_time,
        tension=float(tension),payout_speed=float(y[7]),hook_speed=float(np.linalg.norm(vel)),gear_line_speed=s.drive.gear_omega*radius,
        remaining_distance=float(e.receiver_x-pos[0]+a.distance_error),radius=float(radius))
    capacity=command['capacity'];request=command['request'];brake=command['brake']
    quiet=control_state.quiet_since;hold=control_state.hold_time;arrest_release=control_state.arrest_release_time
    dt=float(min(a.dt,a.cfl*(y[6]/a.cells)/(np.sqrt(m.mechanical.ea/m.mechanical.density)+abs(y[7])),a.duration-s.drive.time))
    if m.self_contact is not None:dt=min(dt,float(.1*np.sqrt(m.mechanical.density/m.self_contact.stiffness)),.1*m.mechanical.density/(m.self_contact.damping+1e-30))
    dt=min(dt,w.drive.contact_step_limit(m,y))
    dt=float(min(dt,w.drive.viscosity_step_limit(m,y)))
    if m.air is not None:dt=min(dt,w.drive.air.step_limit(m.mechanical,m.air,y))
    s=w.step(e,m,s,dt,capacity=capacity,request=request,brake=brake)
    if m.self_contact is not None:
        z=np.asarray(s.drive.mechanical);p=np.vstack((z[:3],z[8:8+3*a.cells].reshape(a.cells,3)))
        minimum_separation=min(minimum_separation,w.drive.contact_join.contact.minimum_distance_raw(p,z[6]/a.cells,m.self_contact.diameter))
    steps+=1;peak=max(peak,tension);error=max(error,abs(w.accounted(e,m,s)-energy))
    if not frames or s.drive.time-frames[-1]['time']>=.01 or s.drive.time>=a.duration:
        z=np.asarray(s.drive.mechanical);positions=np.vstack((z[:3],z[8:8+3*a.cells].reshape(a.cells,3)))
        frame_tension=m.mechanical.ea*max(0.,np.linalg.norm(positions[-1]-positions[-2])/(z[6]/a.cells)-1.)
        frames.append(dict(time=s.drive.time,paid=float(z[6]),speed=float(z[7]),hook_x=float(positions[-1,0]),carrier_x=float(z[0]),tension=float(frame_tension),current=s.drive.electrical[0],captured=s.captured,brake=brake,energy_error=w.accounted(e,m,s)-energy,nodes=positions.tolist()))
report=dict(source_manifest=before,sources_unchanged=before==sources(),duration=a.duration,dt_cap=a.dt,cfl=a.cfl,cells=a.cells,steps=steps,wall_seconds=time.perf_counter()-start,
            peak_tension=peak,max_energy_error=error,capture_time=s.capture_time,capture_point=s.capture_point,missed=s.missed,contact_enabled=a.contact,hard_contact=a.hard_contact,contact_order=a.contact_order,contact_stiffness=a.contact_stiffness,contact_damping=a.contact_damping,minimum_separation_lower_bound=minimum_separation,viscosity=a.viscosity,air_drag=a.air_drag,air_cd=a.air_cd,initial_arch_m=a.arch,transport=a.transport,capture_arrest=a.capture_arrest,capture_brake_capacity=a.capture_brake_capacity,arrest_release_time=arrest_release,quiet_since=quiet,hold_time=hold,frames=frames,final_state=vars(s.drive),scope='Unpromoted supported fixture; not full body or physical acceptance')
report.update(approach_governor=a.approach_governor,distance_error=a.distance_error,initial_accounted_energy=energy,controller_state=vars(control_state))
(a.output/'restart.json').write_bytes(contract.dumps(input_document,s,control_state))
(a.output/'summary.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k not in ('source_manifest','frames','final_state')})

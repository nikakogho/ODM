"""One-clock 120 kg POINT-PAYLOAD winch bench, not a wearable-body mission."""
import argparse,json,time,hashlib
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
from experiments import variational_electrical as d,variational_winding as w,variational_hybrid as h,variational_environment as e
from scripts import n10_pneumatic as pneu,n10_thermal as thermal,n10_drive_loss as loss,n10_mesh as mesh,n10_capacity_events as events,n05_stiff_interval as stiff,variational_restart as restart
from scripts import n10_valves as valve_law
from simulation.src.odm_sim.r30_winding_inputs import reference


def fixture(valves=False):
    mm=w.Model(cells=1,ea=250000.,hook_mass=120.,dry_mass=55.,gravity=(9.81,0.,0.),traverse_rotor_inertia=.001,traverse_rotor_ratio=1.1)
    m=d.Model(mm,d.electrical.from_inputs(reference()),drive_loss=loss.Parameters(),mesh_contact=mesh.Parameters(),thermal=thermal.Parameters(),
              pneumatic=pneu.Brake(plant=pneu.aggregate(pneu.Parameters(),2)),valves=valve_law.Parameters() if valves else None)
    stretch=1+(mm.hook_mass+mm.density/2)*9.81/mm.ea
    s=replace(d.initial(m,stretch=stretch),isolated=True)
    fixed=tuple(i for i in range(mm.size) if i not in (6,7,mm.size-2,mm.size-1))
    env=e.Environment(mm,());selected=h.select(m,s,(0.,None),environment=env,fixed=fixed)
    s=replace(s,mode=events.mode_name(selected))
    return m,env,h.State(s,selected),fixed


def run(output,tolerance=1e-7,bracket=1e-8,blocked=False,valves=False):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);began=time.perf_counter()
    files=[Path(__file__),Path(events.__file__),Path(stiff.__file__)]
    sources={**restart.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    m,env,state,fixed=fixture(valves);initial=state;base=h.accounted(m,state);frames=[];samples=[];intervals=[];joins=[];failure=None
    grid=np.arange(351,dtype=float)*.001
    def record(s,kind='interval',target=None):
        valve=None if m.valves is None else valve_law.evaluate(m.valves,s.drive.valve_state,s.drive.pneumatic_control,s.drive.circuit[1])[1]
        row=pneu.evaluate(d.pneumatic_plant(m,s.drive.q),s.drive.pneumatic_state,s.drive.pneumatic_control,flow_fractions=None if valve is None else valve['flow_fractions'])[1]
        pilot={} if valve is None else dict(bus_voltage_V=s.drive.circuit[1],pilot_heat_J=s.drive.valve_state[2],supply_fraction=s.drive.valve_state[0],exhaust_fraction=s.drive.valve_state[1])
        (frames if target is None else target).append(dict(kind=kind,time_s=s.drive.time,paid_length_m=s.drive.q[6],payload_down_m=s.drive.q[7],payload_speed_m_s=s.drive.v[7],
                           brake_torque_Nm=d.capacity_limits(m,s.drive.thermal_energy,(0.,None),s.drive.pneumatic_state)[1],
                           energy_error_J=h.accounted(m,s)-base,brake_heat_J=s.drive.brake_heat,modes=s.modes,**row,**pilot))
    record(state)
    record(state,'sample',samples)
    try:
        for stop,control in ((.06,pneu.Control(release=True)),(.35,pneu.Control(release=True,powered=False,exhaust_blocked=blocked))):
            state=replace(state,drive=replace(state.drive,pneumatic_control=control))
            while state.drive.time<stop-1e-12:
                if time.perf_counter()-began>600:raise RuntimeError('Bounded supported campaign review budget')
                dt=min(.01,stop-state.drive.time)
                times=np.clip(grid[(grid>samples[-1]['time_s']+1e-12)&(grid>=state.drive.time-1e-12)&(grid<=state.drive.time+dt+1e-12)]-state.drive.time,0.,dt)
                state,row=stiff.advance(m,env,state,dt,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=tolerance,maximum_step=.0005,
                    sample_times=times,on_sample=lambda s:record(s,'sample',samples))
                intervals.append(row);record(state,'before_'+row['event'] if row['event'] else 'interval')
                if row['event']:
                    if len(joins)>=20:raise RuntimeError('Bounded event count exceeded')
                    state,join=events.transition(m,env,state,row['event'],caps=(0.,None),fixed=fixed,bracket_s=bracket)
                    joins.append(join);record(state,'after_'+row['event'])
        if len(samples)!=len(grid) or max(abs(s['time_s']-t) for s,t in zip(samples,grid))>1e-12:raise RuntimeError('Complete uniform physical-time sampling required')
        if max(abs(r['energy_error_J']) for r in (*frames,*samples))>1e-5:raise RuntimeError('Global 1e-5 J energy gate failed')
    except Exception as error:failure=repr(error)
    after={**restart.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    summary=dict(completed=failure is None,failure=failure,elapsed_s=time.perf_counter()-began,sources=sources,sources_unchanged=sources==after,
                 tolerance=tolerance,event_bracket_s=bracket,exhaust_blocked=blocked,model=asdict(m),initial_state=asdict(initial),final_state=asdict(state),
                 frames=frames,samples=samples,comparison_protocol='n10-pneumatic-dense-v1',intervals=intervals,joins=joins,
                 scope='Fixed winch housing with actual 120 kg point payload and one compliant cable cell. Not wearer/harness/receiver dynamics; provisional pneumatic plant. Optional reduced valve lag/pilot power, no measured flow, response or thermal ratings.')
    (output/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k in ('completed','failure','elapsed_s','sources_unchanged')}))
    if failure or sources!=after:raise RuntimeError('Supported mission not accepted')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--tolerance',type=float,default=1e-7);p.add_argument('--bracket',type=float,default=1e-8);p.add_argument('--blocked',action='store_true');p.add_argument('--valves',action='store_true');args=p.parse_args()
    run(args.output,args.tolerance,args.bracket,args.blocked,args.valves)

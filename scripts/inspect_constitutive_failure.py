"""Replay one failed adaptive interval and retain constitutive switch evidence."""
import argparse,json,sys
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import resume_rotating_lifecycle as resume,adaptive_trial
from experiments import variational_capture as c,variational_supervisor as supervisor,variational_winding as w

p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--minimum-step',type=float);p.add_argument('--maximum-depth',type=int);a=p.parse_args()
if a.output.exists():p.error('Refusing overwrite')
report,m,base,receiver,state,params,control=resume.load(a.input);q=np.array(state.hybrid.drive.q);v=np.array(state.hybrid.drive.v);now=state.hybrid.drive.time
clock=supervisor.State(control,report['supervisor']['next_tick'],tuple(report['supervisor']['held']));clock_params=supervisor.Parameters(params,report['controller_period']);caps,request,brake=clock.held
dt=report['dt_scale']*min(.0001,.04*q[6]/m.mechanical.cells/(np.sqrt(m.mechanical.ea/m.mechanical.density)+abs(v[6])));dt=float(min(dt,supervisor.step_limit(clock_params,clock,now)))
records=[];tolerances=adaptive_trial.Tolerances(**report['adaptive_tolerances'])
if a.minimum_step is not None:tolerances=replace(tolerances,minimum_step=a.minimum_step)
if a.maximum_depth is not None:tolerances=replace(tolerances,maximum_depth=a.maximum_depth)
def observe(s):
    q=np.array(s.hybrid.drive.q);v=np.array(s.hybrid.drive.v);points,maps=w.kinematics(m.mechanical,q)[3:];h=q[6]/m.mechanical.cells;strain=[];rates=[]
    for i in range(m.mechanical.cells):
        edge=points[i+1]-points[i];length=np.linalg.norm(edge);stretch=length/h;mapping=(edge/length)@(maps[i+1]-maps[i])/h;mapping[6]-=stretch/q[6]
        strain.append(float(stretch-1));rates.append(float(mapping@v))
    return dict(time=s.hybrid.drive.time,strain=strain,strain_rates=rates)
def advance(s,dt):
    end=c.step(m,base,receiver,s,dt,clutch_capacity=caps,request=request,brake_capacity=brake);records.append(dict(dt=dt,before=observe(s),after=observe(end)));return end
try:
    end,statistics=adaptive_trial.lifecycle_step(advance,state,dt,tolerances=tolerances);error=None
except Exception as found:error=repr(found);statistics=None
result=dict(input=str(a.input),start=observe(state),dt=dt,error=error,statistics=statistics,trials=records,tolerances=asdict(tolerances),final_state=None if error else asdict(end),max_energy_error=None if error else abs(c.accounted(m,base,receiver,end)-report['energy_reference']))
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(dict(start=result['start'],error=error,calls=len(records),last_trials=records[-4:]))

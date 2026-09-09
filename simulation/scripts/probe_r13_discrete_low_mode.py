"""Quantify implicit numerical damping against an independent low axial mode."""
import argparse
import hashlib
from pathlib import Path
import sys
import time
import numpy as np
import mujoco
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.scripts.probe_r13_compiled_contact_engine import xml
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.run_regression import manifest


def run(cells,dt,duration):
    steps=2*int(np.ceil(duration/dt/2)); dt=duration/steps; h=1./cells
    mass=np.full(cells,.015*h); mass[-1]=.1+.015*h/2
    stiffness=np.diag(np.full(cells,2*2.5e6/h)); stiffness[-1,-1]=2.5e6/h
    for i in range(cells-1): stiffness[i,i+1]=stiffness[i+1,i]=-2.5e6/h
    inv=1/np.sqrt(mass); values,vectors=np.linalg.eigh(inv[:,None]*stiffness*inv[None,:])
    mode=inv*vectors[:,0]; mode*=1e-5/max(abs(mode)); omega=np.sqrt(values[0])
    source=xml(cells,dt).replace('integrator="RK4"','integrator="discrete"')
    model=mujoco.MjModel.from_xml_string(source); data=mujoco.MjData(model)
    equilibrium=100./2.5e6*np.arange(1,cells+1)/cells
    data.qpos[::3]=equilibrium+mode; data.qfrc_applied[-3]=100.; mujoco.mj_forward(model,data)
    initial=sum(data.energy)-100.*data.qpos[-3]
    energy_equilibrium=-.5*100.**2/2.5e6
    oscillation_energy=initial-energy_equilibrium
    start=time.perf_counter(); mujoco.mj_step(model,data,nstep=steps//2)
    spec=mujoco.mjtState.mjSTATE_INTEGRATION; saved=np.empty(mujoco.mj_stateSize(model,spec)); mujoco.mj_getState(model,data,saved,spec)
    mujoco.mj_step(model,data,nstep=steps//2); elapsed=time.perf_counter()-start; mujoco.mj_forward(model,data)
    final=np.r_[data.qpos,data.qvel].copy(); loss=initial-(sum(data.energy)-100.*data.qpos[-3])
    expected_q=mode*np.cos(omega*duration); expected_v=-mode*omega*np.sin(omega*duration)
    qerror=max(abs(data.qpos[::3]-equilibrium-expected_q)); verror=max(abs(data.qvel[::3]-expected_v))
    resumed=mujoco.MjData(model); mujoco.mj_setState(model,resumed,saved,spec); mujoco.mj_forward(model,resumed); mujoco.mj_step(model,resumed,nstep=steps//2)
    return {'cells':cells,'dt':dt,'duration':duration,'steps':steps,'elapsed_s':elapsed,'frequency_rad_s':omega,
            'position_error_m':qerror,'velocity_error_m_s':verror,'numerical_loss_j':loss,
            'initial_oscillation_energy_j':oscillation_energy,'relative_energy_loss':loss/oscillation_energy,
            'restart_exact':np.array_equal(final,np.r_[resumed.qpos,resumed.qvel]),
            'warnings':[int(w.number) for w in data.warning],'xml_sha256':hashlib.sha256(source.encode()).hexdigest()}


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args(); out=a.output
    if out.exists(): raise SystemExit('Refusing to overwrite low-mode probe')
    out.mkdir(parents=True); before=manifest(); rows=[]
    for cells in (16,32,64):
        for dt in (2e-6,1e-6,5e-7,1e-7):
            try: row=run(cells,dt,.001); row['failure']=None
            except Exception as exc: row={'cells':cells,'dt':dt,'failure':str(exc)}
            rows.append(row); (out/'partial.json').write_text(dumps({'rows':rows})); print(dumps(row),flush=True)
    (out/'summary.json').write_text(dumps({'rows':rows,'source_manifest':before,'sources_unchanged':before==manifest(),
        'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'mujoco':mujoco.__version__,
        'scope':'Damping/error characterization only. Stable does not mean accurate; losses are numerical, not physical heat.'}))

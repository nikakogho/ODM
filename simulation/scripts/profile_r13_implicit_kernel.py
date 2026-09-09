"""Diagnostic timing of independent force/Jacobian components."""
import cProfile
import io
import json
from pathlib import Path
import pstats
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import probe_r13_implicit_penalty as solver
from simulation.scripts import r13_penalty_jacobian_probe as jac
from simulation.src.odm_sim.r13_reporting import dumps


if __name__=='__main__':
    fixture=json.loads((ROOT/'simulation/results/r13-fixed-material-capstan-chunked/turns-6.0-mesh-32-initial.json').read_text()); c=fixture['cable']
    row=json.loads((ROOT/'simulation/results/r13-implicit-penalty-banded/partial.json').read_text())['rows'][0]
    x=np.array(row['final_positions']); v=np.array(row['final_velocity']); rest=np.array(c['reference_lengths']); mass=np.array(c['payload_masses'])
    mass[:-1]+=.5*c['density']*rest; mass[1:]+=.5*c['density']*rest; external=np.array(fixture['external_force']); dt=1e-6; delta=v*dt
    functions={'forces':lambda:solver.forces(x,delta,rest,mass,c['ea'],1e9,.0325,.2,1e-6,dt),
               'conservative_jacobian':lambda:jac.conservative(x,rest,c['ea'],1e9,.0325),
               'friction_jacobian':lambda:jac.friction(x,delta,rest,1e9,.0325,.2,1e-6,dt)}
    for name,function in functions.items():
        function(); start=time.perf_counter()
        for _ in range(100): function()
        print(name,(time.perf_counter()-start)/100,flush=True)
    profile=cProfile.Profile(); profile.enable()
    result=solver.step(x,v,rest,mass,c['ea'],1e9,.0325,.2,1e-6,external,dt)
    profile.disable(); stream=io.StringIO(); pstats.Stats(profile,stream=stream).sort_stats('cumulative').print_stats(18)
    print(stream.getvalue()); print(dumps({'iterations':result[-2],'force_calls':result[-1]}))

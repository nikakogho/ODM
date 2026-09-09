"""Save independent dry-rotor trajectory/error evidence, not full-cable validation."""
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.r1304_exact_dry_rotor import advance
from simulation.scripts.r13_monolithic_coulomb import step
from simulation.scripts.r13_radau_rotor import Model
from simulation.scripts.run_regression import manifest
from simulation.src.odm_sim.r13_reporting import dumps


def main():
    output=ROOT/'simulation/results/r1304-independent-reference'
    if output.exists(): raise ValueError('Refusing overwrite')
    before=manifest(); rows=[]; x=np.array([[.9,-.01,0.],[.9,.01,0.]])
    model=Model(np.array([.02]),np.ones(2),radius=1.,ea=100.,stiffness=5000.,mu=.2,pinned=(0,1))
    cold_start=time.perf_counter(); step(model,x,np.zeros_like(x),0.,10.,.001,solver='banded')
    cold=time.perf_counter()-cold_start
    for dt in (.001,.0005,.00025):
        angle=0.; omega=10.; heat=0.; loss=0.; work=0.; aa=0.; ww=10.; hh=0.; elapsed=0.; trace=[]; start=time.perf_counter()
        for duration,torque in ((.04,1.),(.08,-3.),(.12,0.)):
            for _ in range(round(duration/dt)):
                result=step(model,x,np.zeros_like(x),angle,omega,dt,torque=torque,tolerance=1e-10,solver='banded')
                angle,omega=result.angle,result.omega; heat+=result.friction_heat_J; loss+=result.algorithmic_loss_J; work+=result.shaft_work_J
                ref=advance(aa,ww,dt,torque,.002,1.8); aa,ww=ref['angle'],ref['omega']; hh+=ref['heat_J']; elapsed+=dt
                trace.append(dict(time_s=elapsed,angle=angle,omega=omega,exact_angle=aa,exact_omega=ww,heat_J=heat,exact_heat_J=hh,numerical_loss_J=loss))
        rows.append(dict(dt=dt,trace=trace,elapsed_s=time.perf_counter()-start,max_angle_error=max(abs(p['angle']-p['exact_angle']) for p in trace),
                         heat_error_J=abs(heat-hh),numerical_loss_J=loss,energy_defect_J=.001*(omega**2-100)+heat+loss-work))
    gates=dict(refinement=all(b[k]<.6*a[k] for a,b in zip(rows,rows[1:]) for k in ('max_angle_error','heat_error_J','numerical_loss_J')),
               angle_error=rows[-1]['max_angle_error']<.01,energy=all(abs(r['energy_defect_J'])<1e-9 for r in rows),sources_unchanged=before==manifest())
    output.mkdir(parents=True)
    (output/'summary.json').write_text(dumps(dict(rows=rows,gates=gates,passed=all(gates.values()),cold_first_step_s=cold,source_manifest=before,
        parameters=dict(inertia=.002,capacity_Nm=1.8,initial_omega=10.,piecewise_torques=[[.04,1.],[.08,-3.],[.12,0.]]),
        scope='Independent exact dry-rotor limit with fixed cable; not independent validation of the deforming six-turn cable. Timings are local concurrent-host observations.')))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(11,4.4)); fine=rows[-1]['trace']
    axes[0].plot([p['time_s'] for p in fine],[p['exact_omega'] for p in fine],label='Independent exact reference',color='black')
    for row in rows:
        axes[0].plot([p['time_s'] for p in row['trace']],[p['omega'] for p in row['trace']],label=f"Solver dt={row['dt']*1000:g} ms",alpha=.7)
    axes[0].set(xlabel='Time (s)',ylabel='Rotor speed (rad/s)',title='Stop, hold, reverse, stop'); axes[0].legend(fontsize=8)
    axes[1].loglog([r['dt'] for r in rows],[r['max_angle_error'] for r in rows],'o-')
    axes[1].set(xlabel='Time step (s)',ylabel='Maximum angle error (rad)',title='Error against independent exact solution')
    fig.suptitle('R13.04 reference: fixed cable, one rotor — not the complete cable/body system')
    for ax in axes: ax.grid(alpha=.2)
    fig.tight_layout(); fig.savefig(output/'reference.png',dpi=140); plt.close(fig)
    print(dumps(dict(gates=gates,cold_first_step_s=cold,rows=[{k:v for k,v in r.items() if k!='trace'} for r in rows])))


if __name__=='__main__': main()

"""Compare actual cable deformation with an independent matrix-exponential limit."""
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.r1304_linear_chain_reference import propagator,system
from simulation.scripts.r13_monolithic_coulomb import step
from simulation.scripts.r13_radau_rotor import Model
from simulation.scripts.run_regression import manifest
from simulation.src.odm_sim.r13_reporting import dumps


def campaign():
    rest=np.ones(3); mass=np.array([1.,1.5,2.,1.]); ea=1000.; preload=10.
    base=np.column_stack((np.full(4,2.),np.zeros(4),np.arange(4)*1.01))
    external=np.zeros_like(base); external[-1,2]=preload
    model=Model(rest,mass,ea=ea,radius=1.,pinned=(0,),external_forces=external)
    q=np.array([.001,-.0005,.0007]); speed=np.array([.005,-.006,.002]); rows=[]
    _,K=system(rest,mass[1:],ea); e0=.5*q@K@q+.5*np.dot(mass[1:],speed**2)
    for dt in (.002,.001,.0005,.00025,.000125):
        x=base.copy(); x[1:,2]+=q; v=np.zeros_like(x); v[1:,2]=speed
        exact=np.r_[q,speed]; P=propagator(rest,mass[1:],ea,dt); trace=[]; loss=0.; start=time.perf_counter()
        for index in range(round(.2/dt)):
            result=step(model,x,v,0.,0.,dt,tolerance=1e-10,solver='banded'); x,v=result.positions,result.velocity; exact=P@exact
            loss+=result.algorithmic_loss_J; numerical=x[1:,2]-base[1:,2]
            trace.append(dict(time_s=(index+1)*dt,displacement_m=numerical,exact_displacement_m=exact[:3],velocity_m_s=v[1:,2],exact_velocity_m_s=exact[3:]))
            if np.any(np.diff(x[:,2])<=rest): raise RuntimeError('Reference left the taut domain')
            if abs(result.friction_heat_J)>1e-12: raise RuntimeError('No-contact reference produced friction heat')
        energy=.5*numerical@K@numerical+.5*np.dot(mass[1:],v[1:,2]**2)
        rows.append(dict(dt=dt,trace=trace,elapsed_s=time.perf_counter()-start,
                         position_error_m=max(float(np.max(abs(p['displacement_m']-p['exact_displacement_m']))) for p in trace),
                         velocity_error_m_s=max(float(np.max(abs(p['velocity_m_s']-p['exact_velocity_m_s']))) for p in trace),
                         numerical_loss_J=loss,energy_defect_J=energy+loss-e0))
        rows[-1]['relative_position_error']=rows[-1]['position_error_m']/max(float(np.max(abs(p['exact_displacement_m']))) for p in trace)
        rows[-1]['relative_velocity_error']=rows[-1]['velocity_error_m_s']/max(float(np.max(abs(p['exact_velocity_m_s']))) for p in trace)
    return rows


def main():
    output=ROOT/'simulation/results/r1304-elastic-reference-v2'
    if output.exists(): raise ValueError('Refusing overwrite')
    before=manifest(); rows=campaign()
    gates=dict(refinement=all(b[k]<.6*a[k] for a,b in zip(rows,rows[1:]) for k in ('position_error_m','velocity_error_m_s','numerical_loss_J')),
               position_error=rows[-1]['position_error_m']<5e-5,velocity_error=rows[-1]['velocity_error_m_s']<.003,
               one_percent_trajectory=max(rows[-1]['relative_position_error'],rows[-1]['relative_velocity_error'])<.01,
               energy=all(abs(r['energy_defect_J'])<1e-10 for r in rows),sources_unchanged=before==manifest())
    output.mkdir(parents=True); (output/'summary.json').write_text(dumps(dict(rows=rows,gates=gates,passed=all(gates.values()),source_manifest=before,
        scope='Independent exact matrix-exponential limit: three taut axial elements, fixed first node, constant preload, no cylinder contact. Not the six-turn contact solution.')))
    print(dumps(dict(gates=gates,rows=[{k:v for k,v in r.items() if k!='trace'} for r in rows])))


if __name__=='__main__': main()

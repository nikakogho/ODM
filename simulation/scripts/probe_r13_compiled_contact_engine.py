"""Optional compiled fixed-material solver gate against exact axial modes.

Every material mass remains present. This is NOT a capstan/contact/body seal.
MuJoCo 3.12 supplies no position-implicit integrator; use resolved RK4 here.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import time
import numpy as np
import mujoco
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.scripts.run_regression import manifest


def xml(cells,dt):
    length=1.; density=.015; ea=2.5e6; h=length/cells
    bodies=[]; tendons=[]
    for i in range(1,cells+1):
        mass=density*h if i<cells else density*h/2+.1
        bodies.append(f'<body name="b{i}" pos="{i*h:.17g} 0 0"><inertial pos="0 0 0" mass="{mass:.17g}" diaginertia="1e-8 1e-8 1e-8"/>'
                      '<joint type="slide" axis="1 0 0"/><joint type="slide" axis="0 1 0"/><joint type="slide" axis="0 0 1"/>'
                      f'<site name="s{i}" size=".001"/></body>')
        tendons.append(f'<spatial name="t{i}" stiffness="{ea/h:.17g}" springlength="0 {h:.17g}"><site site="s{i-1}"/><site site="s{i}"/></spatial>')
    # Flex geometry can later supply segment contact; this prerequisite tests
    # only exact finite-EA tension-only edges, without contact regularization.
    return f'<mujoco><option timestep="{dt:.17g}" gravity="0 0 0" integrator="RK4"><flag autoreset="disable" energy="enable"/></option><worldbody><site name="s0" size=".001"/>{"".join(bodies)}</worldbody><tendon>{"".join(tendons)}</tendon></mujoco>'


def exact(cells,duration,perturbation):
    h=1./cells; masses=np.full(cells,.015*h); masses[-1]=.015*h/2+.1
    k=np.zeros((cells,cells)); spring=2.5e6/h
    for i in range(cells):
        k[i,i]+=spring
        if i: k[i-1,i-1]+=spring; k[i-1,i]-=spring; k[i,i-1]-=spring
    inverse=1/np.sqrt(masses); frequencies2,vectors=np.linalg.eigh(inverse[:,None]*k*inverse[None,:])
    start=np.zeros(cells); start[-1]=perturbation; modal=vectors.T@(start/inverse)
    omega=np.sqrt(frequencies2)
    return inverse*(vectors@(modal*np.cos(omega*duration))),inverse*(vectors@(-modal*omega*np.sin(omega*duration)))


def run(cells,fraction,duration,out,integrator='RK4'):
    crossing=(1./cells)/np.sqrt(2.5e6/.015); steps=int(np.ceil(duration/(fraction*crossing)))
    if steps%2: steps+=1
    dt=duration/steps; source=xml(cells,dt).replace('integrator="RK4"',f'integrator="{integrator}"'); name=f'cells-{cells}-fraction-{fraction}'
    (out/(name+'.xml')).write_text(source,encoding='utf-8')
    model=mujoco.MjModel.from_xml_string(source); state=mujoco.MjData(model)
    equilibrium=100./2.5e6*np.arange(1,cells+1)/cells
    state.qpos[::3]=equilibrium; state.qfrc_applied[-3]=100.
    mujoco.mj_forward(model,state)
    equilibrium_acceleration=float(np.max(abs(state.qacc)))
    perturbation=1e-8; state.qpos[-3]+=perturbation; mujoco.mj_forward(model,state)
    def accounted(s):
        mujoco.mj_forward(model,s)
        return float(sum(s.energy)-100.*s.qpos[-3])
    initial=accounted(state); begin=time.perf_counter()
    mujoco.mj_step(model,state,nstep=steps//2)
    spec=mujoco.mjtState.mjSTATE_INTEGRATION; snapshot=np.zeros(mujoco.mj_stateSize(model,spec))
    mujoco.mj_getState(model,state,snapshot,spec)
    mujoco.mj_step(model,state,nstep=steps//2); elapsed=time.perf_counter()-begin
    final=np.r_[state.qpos,state.qvel].copy(); energy_error=accounted(state)-initial
    expected_q,expected_v=exact(cells,duration,perturbation)
    qerror=float(np.max(abs(state.qpos[::3]-equilibrium-expected_q)))
    verror=float(np.max(abs(state.qvel[::3]-expected_v)))
    resumed=mujoco.MjData(model); mujoco.mj_setState(model,resumed,snapshot,spec)
    mujoco.mj_forward(model,resumed); mujoco.mj_step(model,resumed,nstep=steps//2)
    restart_exact=bool(np.array_equal(final,np.r_[resumed.qpos,resumed.qvel]))
    warnings={str(i):int(w.number) for i,w in enumerate(state.warning) if w.number}
    return {'cells':cells,'wave_fraction':fraction,'dt':dt,'steps':steps,'duration':duration,'elapsed_s':elapsed,
            'equilibrium_acceleration':equilibrium_acceleration,'position_error':qerror,'velocity_error':verror,
            'energy_error':energy_error,'restart_exact':restart_exact,'warnings':warnings,
            'xml_sha256':hashlib.sha256(source.encode()).hexdigest(),
            'mass_dynamic':float(sum(model.body_mass)),'expected_dynamic_mass':.1+.015*(1.-.5/cells)}


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); parser.add_argument('--duration',type=float,default=.001)
    parser.add_argument('--integrator',default='RK4',choices=('RK4','discrete'))
    parser.add_argument('--fractions',type=float,nargs='+',default=(.2,.1))
    args=parser.parse_args(); out=args.output
    if out.exists(): raise SystemExit('Refusing to overwrite engine probe')
    if not np.isfinite(args.duration) or args.duration<=0: raise SystemExit('Invalid duration')
    if .1 not in args.fractions or any(not np.isfinite(x) or x<=0 for x in args.fractions):
        raise SystemExit('Positive finite wave fractions must include the existing 0.1 comparison gate')
    out.mkdir(parents=True); before=manifest(); rows=[]
    inputs={'mujoco':mujoco.__version__,'numpy':np.__version__,'python':platform.python_version(),
            'environment':{d.metadata['Name']:d.version for d in importlib.metadata.distributions()},
            'source_manifest':before,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'duration':args.duration,'integrator':args.integrator,'fractions':args.fractions,'scope':'Fixed-material 1D finite-EA axial chain only; no guide, contact, storage, body or electrical integration.'}
    (out/'inputs.json').write_text(json.dumps(inputs,indent=2),encoding='utf-8')
    for cells in (16,32,64):
        for fraction in args.fractions:
            try: row=run(cells,fraction,args.duration,out,args.integrator); row['failure']=None
            except Exception as exc: row={'cells':cells,'wave_fraction':fraction,'failure':str(exc)}
            rows.append(row); (out/'partial.json').write_text(json.dumps({'rows':rows},indent=2),encoding='utf-8'); print(json.dumps(row),flush=True)
    complete=all(r['failure'] is None for r in rows)
    gates={'finished':complete,'no_warnings':complete and all(not r['warnings'] for r in rows),
           'source_unchanged':before==manifest(),'exact_restarts':complete and all(r['restart_exact'] for r in rows),
           'force_equilibrium':complete and max(r['equilibrium_acceleration'] for r in rows)<1e-3,
           'fine_position_under_1e_10':complete and max(r['position_error'] for r in rows if r['wave_fraction']==.1)<1e-10,
           'fine_velocity_under_1e_4':complete and max(r['velocity_error'] for r in rows if r['wave_fraction']==.1)<1e-4,
           'energy_under_1e_8':complete and max(abs(r['energy_error']) for r in rows)<1e-8,
           'mass_exact':complete and all(abs(r['mass_dynamic']-r['expected_dynamic_mass'])<1e-14 for r in rows)}
    report={'gates':gates,'bounded_probe_passed':all(gates.values()),'rows':rows,'R13_complete':False,
            'inputs_sha256':hashlib.sha256((out/'inputs.json').read_bytes()).hexdigest(),'scope':inputs['scope']}
    (out/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8'); print(json.dumps(gates))

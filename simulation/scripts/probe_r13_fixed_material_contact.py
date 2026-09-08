"""Finite cable/plane friction qualification, separate from capstan claims."""
from dataclasses import asdict
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import xml.etree.ElementTree as ET
import numpy as np
import mujoco
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_fixed_material_engine as cable
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.run_regression import manifest


def run(mu,dt,impedance,out):
    c=cable.Cable(((0.,0.,.00251),(.1,0.,.00251)),(.1,),(0.,0.))
    root=cable.document(c,dt,(0.,0.,-9.81),contact=True,friction=mu)
    settings={'condim':'1' if mu==0 else '3','friction':cable.numbers((mu,0.,0.)),
              'solref':'.0001 1','solimp':cable.numbers((impedance,impedance,.001))}
    root.find('.//flex/contact').attrib.update(settings)
    ET.SubElement(root.find('worldbody'),'geom',name='floor',type='plane',size='1 1 .1',**settings)
    source=ET.tostring(root,encoding='unicode'); name=f'mu-{mu}-dt-{dt}-imp-{impedance}'
    (out/(name+'.xml')).write_text(source,encoding='utf-8')
    model=mujoco.MjModel.from_xml_string(source); data=mujoco.MjData(model); begin=time.perf_counter()
    mujoco.mj_step(model,data,nstep=round(.01/dt)); mujoco.mj_forward(model,data)
    weight=sum(c.masses)*9.81; settled_normal=float(sum(data.qfrc_constraint[2::3])); settled_vz=float(max(abs(data.qvel[2::3])))
    data.qvel[::3]=.1; initial_vz=float(np.mean(data.qvel[2::3])); count=round(.005/dt)
    mujoco.mj_step(model,data,nstep=count//2)
    spec=mujoco.mjtState.mjSTATE_INTEGRATION; snapshot=np.zeros(mujoco.mj_stateSize(model,spec)); mujoco.mj_getState(model,data,snapshot,spec)
    mujoco.mj_step(model,data,nstep=count-count//2); mujoco.mj_forward(model,data)
    expected=.1-mu*9.81*count*dt; actual=float(np.mean(data.qvel[::3])); force=data.qfrc_constraint.reshape(-1,3).sum(axis=0)
    resumed=mujoco.MjData(model); mujoco.mj_setState(model,resumed,snapshot,spec); mujoco.mj_forward(model,resumed)
    mujoco.mj_step(model,resumed,nstep=count-count//2); mujoco.mj_forward(model,resumed)
    return {'mu':mu,'dt':dt,'impedance':impedance,'elapsed_s':time.perf_counter()-begin,
            'settled_normal_error':abs(settled_normal-weight),'settled_vz':settled_vz,'expected_vx':expected,'actual_vx':actual,
            'velocity_error':abs(actual-expected),'final_vz':float(np.mean(data.qvel[2::3])),
            'impulse_velocity_error':abs(actual-(expected-mu*(float(np.mean(data.qvel[2::3]))-initial_vz))),
            'friction_balance_error':float(abs(force[0]+mu*force[2])),
            'restart_exact':bool(np.array_equal(data.qpos,resumed.qpos) and np.array_equal(data.qvel,resumed.qvel)),
            'warnings':[int(w.number) for w in data.warning],'contacts':data.ncon,'final_q':data.qpos.tolist(),
            'xml_sha256':hashlib.sha256(source.encode()).hexdigest()}


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args(); out=args.output
    if out.exists(): raise SystemExit('Refusing to overwrite contact probe')
    out.mkdir(parents=True); before=manifest()
    inputs={'mujoco':mujoco.__version__,'numpy':np.__version__,'source_manifest':before,
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Tension-only material segment on horizontal plane; soft-contact law, not capstan transfer or structural compliance.'}
    (out/'inputs.json').write_text(json.dumps(inputs,indent=2),encoding='utf-8'); rows=[]
    for mu in (0.,.2):
        for impedance in (.9,.99,.999,.9999):
            for dt in (2e-7,1e-7):
                try: row=run(mu,dt,impedance,out); row['failure']=None
                except Exception as exc: row={'mu':mu,'impedance':impedance,'dt':dt,'failure':str(exc)}
                rows.append(row); (out/'partial.json').write_text(json.dumps({'rows':rows},indent=2),encoding='utf-8'); print(json.dumps(row),flush=True)
    complete=all(r['failure'] is None for r in rows)
    gates={'completed':complete,'unchanged_sources':before==manifest(),'no_warnings':complete and all(not any(r['warnings']) for r in rows),
           'exact_restarts':complete and all(r['restart_exact'] for r in rows),
           'static_weight_balance_under_1e_7_N':complete and max(r['settled_normal_error'] for r in rows)<1e-7,
           'sliding_velocity_under_1e_4_m_s':complete and max(r['velocity_error'] for r in rows)<1e-4,
           'friction_balance_under_1e_6_N':complete and max(r['friction_balance_error'] for r in rows)<1e-6}
    report={'gates':gates,'bounded_probe_passed':all(gates.values()),'rows':rows,'R13_complete':False,'scope':inputs['scope']}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8'); print(dumps(gates))

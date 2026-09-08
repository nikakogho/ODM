"""High-normal-load holding/slide onset probe for candidate contact settings."""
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


def run(load,normal,noslip,dt,out,integrator='RK4'):
    c=cable.Cable(((0.,0.,.00251),(.1,0.,.00251)),(.1,),(0.,0.))
    root=cable.document(c,dt,contact=True,friction=.2)
    root.find('option').set('noslip_iterations',str(noslip))
    root.find('option').set('integrator',integrator)
    params={'condim':'3','friction':'.2 0 0','solref':'.0001 1','solimp':'.9999 .9999 .001'}
    root.find('.//flex/contact').attrib.update(params)
    ET.SubElement(root.find('worldbody'),'geom',name='floor',type='plane',size='1 1 .1',**params)
    source=ET.tostring(root,encoding='unicode'); name=f'load-{load}-normal-{normal}-noslip-{noslip}-dt-{dt}'
    (out/(name+'.xml')).write_text(source,encoding='utf-8'); model=mujoco.MjModel.from_xml_string(source); data=mujoco.MjData(model)
    data.qfrc_applied[2::3]=-normal/2; begin=time.perf_counter(); mujoco.mj_step(model,data,nstep=round(.002/dt)); mujoco.mj_forward(model,data)
    start=data.qpos.copy(); data.qfrc_applied[::3]=load/2
    trace=[]; count=round(.001/dt); stride=count//20
    for i in range(21):
        mujoco.mj_forward(model,data); force=data.qfrc_constraint.reshape(-1,3).sum(axis=0)
        trace.append({'time':i*stride*dt,'vx':float(np.mean(data.qvel[::3])),'vz':float(np.mean(data.qvel[2::3])),
                      'x':float(np.mean(data.qpos[::3]-start[::3])),'normal':float(force[2]),'tangent':float(force[0]),
                      'friction_power':float(data.qfrc_constraint[::3]@data.qvel[::3]),'contacts':data.ncon})
        if i<20: mujoco.mj_step(model,data,nstep=stride)
    expected_speed=max(0.,load-.2*normal)/sum(c.masses)*count*dt
    return {'load':load,'normal':normal,'noslip':noslip,'dt':dt,'integrator':integrator,'trace':trace,'elapsed_s':time.perf_counter()-begin,
            'expected_sliding_speed':expected_speed,'final_speed_error':abs(trace[-1]['vx']-expected_speed),
            'maximum_positive_friction_power':max(t['friction_power'] for t in trace),
            'warnings':[int(w.number) for w in data.warning],'xml_sha256':hashlib.sha256(source.encode()).hexdigest()}


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--integrator',choices=('RK4','implicitfast'),default='RK4')
    parser.add_argument('--dt',type=float,nargs='+',default=(2e-7,1e-7))
    args=parser.parse_args(); out=args.output
    if any(not np.isfinite(dt) or dt<=0 for dt in args.dt): raise SystemExit('Invalid timestep')
    if out.exists(): raise SystemExit('Refusing to overwrite holding probe')
    out.mkdir(parents=True); before=manifest(); rows=[]
    inputs={'source_manifest':before,'mujoco':mujoco.__version__,'numpy':np.__version__,'integrator':args.integrator,'timesteps':args.dt,
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Applied normal/tangential forces on a short segment; contact preflight, not capstan or body support.'}
    (out/'inputs.json').write_text(dumps(inputs),encoding='utf-8')
    for normal in (.1,100.):
        for ratio in (.1,.3):
            for noslip in (0,10):
                for dt in args.dt:
                    try: row=run(ratio*normal,normal,noslip,dt,out,args.integrator); row['failure']=None
                    except Exception as exc: row={'normal':normal,'ratio':ratio,'noslip':noslip,'dt':dt,'failure':str(exc)}
                    rows.append(row); (out/'partial.json').write_text(dumps({'rows':rows}),encoding='utf-8')
                    print(dumps({k:row[k] for k in ('normal','noslip','dt','failure')}),flush=True)
    report={'rows':rows,'sources_unchanged':before==manifest(),'R13_complete':False,'scope':inputs['scope']}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')

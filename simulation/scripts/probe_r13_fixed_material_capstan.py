"""Evolving separated-wrap geometry under endpoint loads; experimental only."""
from dataclasses import asdict
import argparse
import hashlib
import json
import math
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


def fixture(turns,per_turn,ratio):
    radius=.03; rope_radius=.0025; pitch=.0055; count=round(turns*per_turn)
    angles=np.linspace(0.,turns*2*np.pi,count+1); delta=angles[1]-angles[0]
    vertex_radius=(radius+rope_radius)/np.cos(delta/2)
    points=np.column_stack((vertex_radius*np.cos(angles),vertex_radius*np.sin(angles),pitch*(angles/(2*np.pi)-turns/2)))
    first=points[1]-points[0]; first/=np.linalg.norm(first)
    last=points[-1]-points[-2]; last/=np.linalg.norm(last)
    points=np.vstack((points[0]-.1*first,points,points[-1]+.1*last))
    lengths=np.linalg.norm(np.diff(points,axis=0),axis=1)
    tensions=np.r_[40.,40.*np.exp(np.log(ratio)*(np.arange(count)+.5)/count),40.*ratio]
    reference=lengths/(1+tensions/2.5e6); payload=np.zeros(len(points)); payload[[0,-1]]=.01
    c=cable.Cable(tuple(tuple(map(float,p)) for p in points),tuple(map(float,reference)),tuple(map(float,payload)))
    force=np.zeros_like(points); force[0]=-40.*first; force[-1]=40.*ratio*last
    return c,force,radius,pitch


def run(turns,per_turn,ratio,duration,out,seconds_budget,chunk_edges=None,integrator='RK4',timestep=None,noslip=10):
    c,force,radius,pitch=fixture(turns,per_turn,ratio)
    count=int(np.ceil(duration/(timestep or (.05*min(c.reference_lengths)/np.sqrt(c.ea/c.density)))))
    count=40*int(np.ceil(count/40)); dt=duration/count
    root=cable.document(c,dt,contact=True,friction=.2,contact_chunk_edges=chunk_edges)
    root.find('option').attrib.update(noslip_iterations=str(noslip),integrator=integrator)
    params={'condim':'3','friction':'.2 0 0','solref':'.0001 1','solimp':'.9999 .9999 .001'}
    for contact in root.findall('.//flex/contact'): contact.attrib.update(params)
    ET.SubElement(root.find('worldbody'),'geom',name='fixed_capstan',type='cylinder',size=cable.numbers((radius,pitch*turns/2+.02)),**params)
    source=ET.tostring(root,encoding='unicode'); name=f'turns-{turns}-mesh-{per_turn}'
    (out/(name+'.xml')).write_text(source,encoding='utf-8')
    (out/(name+'-initial.json')).write_text(dumps({'cable':asdict(c),'external_force':force}),encoding='utf-8')
    model=mujoco.MjModel.from_xml_string(source); data=mujoco.MjData(model); data.qfrc_applied[:]=force.ravel(); mujoco.mj_forward(model,data)
    initial=float(sum(data.energy)); trace=[]; start=time.perf_counter(); failure=None
    for i in range(41):
        mujoco.mj_forward(model,data); positions=np.array(c.points)+data.qpos.reshape(-1,3)
        tension=np.array([c.ea/l0*max(0.,np.linalg.norm(positions[k+1]-positions[k])-l0) for k,l0 in enumerate(c.reference_lengths)])
        trace.append({'time':data.time,'maximum_speed':float(np.max(np.linalg.norm(data.qvel.reshape(-1,3),axis=1))),
                      'contacts':data.ncon,'minimum_contact_distance':float(min((x.dist for x in data.contact),default=0.)),
                      'minimum_tension':float(min(tension)),'maximum_tension':float(max(tension)),
                      'mechanical_energy_minus_external_work':float(sum(data.energy)-force.ravel()@data.qpos-initial)})
        if i==40: break
        if time.perf_counter()-start>seconds_budget: failure='whole-case computation budget exhausted'; break
        mujoco.mj_step(model,data,nstep=count//40)
        if any(w.number for w in data.warning): failure='engine numerical warning'; break
    return {'turns':turns,'per_turn':per_turn,'load_ratio':ratio,'dt':dt,'steps':count,'elapsed_s':time.perf_counter()-start,
            'failure':failure,'trace':trace,'final_positions':(np.array(c.points)+data.qpos.reshape(-1,3)).tolist(),
            'xml_sha256':hashlib.sha256(source.encode()).hexdigest(),'warnings':[int(w.number) for w in data.warning]}


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); parser.add_argument('--duration',type=float,default=1e-4)
    parser.add_argument('--seconds-budget',type=float,default=45.); parser.add_argument('--chunk-edges',type=int)
    parser.add_argument('--integrator',choices=('RK4','discrete'),default='RK4'); parser.add_argument('--dt',type=float)
    parser.add_argument('--noslip',type=int,default=10); args=parser.parse_args(); out=args.output
    if out.exists(): raise SystemExit('Refusing to overwrite capstan probe')
    if not np.isfinite(args.duration) or args.duration<=0 or not np.isfinite(args.seconds_budget) or args.seconds_budget<=0: raise SystemExit('Invalid probe limits')
    if args.dt is not None and (not np.isfinite(args.dt) or args.dt<=0): raise SystemExit('Invalid timestep')
    if args.noslip<0: raise SystemExit('Invalid no-slip iteration count')
    out.mkdir(parents=True); before=manifest()
    inputs={'source_manifest':before,'mujoco':mujoco.__version__,'duration':args.duration,'seconds_budget':args.seconds_budget,'chunk_edges':args.chunk_edges,
            'integrator':args.integrator,'timestep':args.dt,'noslip':args.noslip,
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Fixed cylindrical capstan, finite material nodes and actual endpoint loads. No drive/body/storage connection or claimed static equilibrium.'}
    (out/'inputs.json').write_text(dumps(inputs),encoding='utf-8'); rows=[]
    for turns,ratio in ((.25,1.2),(1.,2.),(6.,25.)):
        for per_turn in (32,64):
            try: row=run(turns,per_turn,ratio,args.duration,out,args.seconds_budget,args.chunk_edges,args.integrator,args.dt,args.noslip)
            except Exception as exc: row={'turns':turns,'per_turn':per_turn,'failure':str(exc)}
            rows.append(row); (out/'partial.json').write_text(dumps({'rows':rows}),encoding='utf-8')
            print(dumps({k:row.get(k) for k in ('turns','per_turn','failure','elapsed_s')}),flush=True)
    report={'rows':rows,'sources_unchanged':before==manifest(),'R13_complete':False,'scope':inputs['scope']}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')

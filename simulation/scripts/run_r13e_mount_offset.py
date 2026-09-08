"""Saved offset geometry and short mechanical refinement campaign."""
from dataclasses import replace,asdict
import argparse
import hashlib
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_storage_chain as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_mount_offset import offset_fixture
from simulation.tests.test_r13_storage_chain import fixture
from simulation.scripts.run_regression import manifest
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args()
    out=args.output
    if out.exists(): raise SystemExit('Refusing to overwrite mount evidence')
    out.mkdir(parents=True); before=manifest(); cases=[]
    for name,factory in (('COM-centered reference',fixture),('offset mount',offset_fixture)):
        model,state=factory(); model=replace(model,numerical_backend='compiled')
        v=np.zeros(17); v[15]=-.03; v[16]=1.; state=m.consistent_state(model,state.q,v)
        cases.append((name,model,state))
    inputs={'cases':[{'name':name,'model':asdict(model),'initial':asdict(state)} for name,model,state in cases],
            'manifest':before,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/'inputs.json').write_text(dumps(inputs),encoding='utf-8')
    rows=[]; geometry=[]
    for name,model,start in cases:
        q=np.array(start.q); u=np.linspace(0.,1.,101)
        paths={side:np.array([function(model,q,x)[0] for x in u]) for side,function in (('feed',m.feed_point),('capstan',m.arc_point),('active',m.active_point))}
        geometry.append({'name':name,'paths':paths,'carrier_COM':q[3:6],'capstan_center':q[3:6]+model.cable.capstan_offset})
        initial=m.evaluate(model,start); pair=[]
        for dt in (1e-5,5e-6):
            state=start; trace=[]
            for i in range(round(1e-4/dt)+1):
                row=m.evaluate(model,state)
                trace.append({'time':state.time,'energy_error':row['energy']-state.work-state.constraint_work-initial['energy'],
                              'momentum_error':max(float(np.max(abs(a-b))) for a,b in zip(row['momenta'],initial['momenta'])),
                              'gap':row['constraint_gap'],'min_normal':row['minimum_normal_per_length']})
                if i<round(1e-4/dt): state=m.step(model,state,dt)
            result={'name':name,'dt':dt,'final':np.r_[state.q,state.v],'trace':trace}; rows.append(result); pair.append(result)
        pair[-1]['coarse_fine_error']=float(np.max(abs(pair[0]['final']-pair[1]['final'])))
    gates={'energy_under_1e_8_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
           'momentum_under_1e_9':max(t['momentum_error'] for r in rows for t in r['trace'])<1e-9,
           'constraint_under_1e_9_m':max(t['gap'] for r in rows for t in r['trace'])<1e-9,
           'contact_retained':min(t['min_normal'] for r in rows for t in r['trace'])>0,
           'refinement_under_1e_9':max(r.get('coarse_fine_error',0.) for r in rows)<1e-9,
           'inputs_unchanged':before==manifest()}
    report={'passed':all(gates.values()),'R13_complete':False,'gates':gates,'rows':rows,'geometry':geometry,
            'inputs_sha256':hashlib.sha256((out/'inputs.json').read_bytes()).hexdigest()}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
    fig=plt.figure(figsize=(12,5),layout='constrained')
    for k,geo in enumerate(geometry):
        ax=fig.add_subplot(1,2,k+1,projection='3d')
        for label,p in geo['paths'].items(): ax.plot(*p.T,label=label)
        ax.scatter(*geo['carrier_COM'],marker='x',s=80,color='black',label='upper-body COM')
        ax.scatter(*geo['capstan_center'],s=35,color='red',label='capstan center')
        ax.set(xlabel='x (m)',ylabel='y (m)',zlabel='z (m)',title=geo['name'],xlim=(-1.1,.3),ylim=(-.4,.15),zlim=(-.1,.15)); ax.legend(fontsize=8)
    fig.suptitle('Saved initial geometry: physical mount offset, not a shifted drawing\nSoft-cable reference; no body shape, harness or support shown')
    fig.savefig(out/'mount-geometry.png',dpi=150)
    print(dumps(gates)); raise SystemExit(0 if report['passed'] else 1)

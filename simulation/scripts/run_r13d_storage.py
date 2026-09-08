"""Finite storage joins the closed spatial material reference, not R13 seal."""
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_storage_chain as m


def fixture():
    storage=m.winding.Helix(density=.2); stored=4*np.pi*storage.arc_per_radian
    feed=.3/1.02; arc=.05*np.pi/2/1.02
    cable=m.spatial.Model(length=float(stored+feed+arc+1.),density=.2)
    p,_=m.winding.point(storage,float(stored))
    model=m.Model(cable,storage,storage_offset=(.05-storage.radius,-.3,float(-p[2])))
    q=np.zeros(17); q[6:9]=(-1.02,.05,0.); q[12]=stored+feed; q[13]=q[12]+arc; q[15]=stored; q[16]=-4*np.pi
    v=np.zeros(17); v[15]=-.03; v[16]=1.
    return model,m.consistent_state(model,q,v)


def trial(dt):
    model,s=fixture(); initial=m.evaluate(model,s); force=np.zeros(17); force[16]=.2
    start=time.perf_counter(); trace=[]; failure=None
    for i in range(round(.002/dt)+1):
        row=m.evaluate(model,s,force)
        trace.append({'time':s.time,'q':s.q,'v':s.v,'energy_error':row['energy']-s.work-s.constraint_work-initial['energy'],
                      'constraint_work':s.constraint_work,'gap':row['constraint_gap'],'speed_error':row['constraint_speed'],
                      'momentum_errors':[float(np.linalg.norm(a-b)) for a,b in zip(initial['momenta'],row['momenta'])],
                      'normal':row['minimum_normal_per_length'],'material_mass':row['material_mass']})
        if i==round(.002/dt): break
        try: s=m.step(model,s,dt,force)
        except m.EnergyError as exc:
            failure={'reason':str(exc),'last_valid_time':s.time,'trial_end_time':s.time+dt}; break
    return {'dt':dt,'elapsed_s':time.perf_counter()-start,'trace':trace,'failure':failure}


if __name__=='__main__':
    out=ROOT/'results/r13d-storage'; out.mkdir(parents=True,exist_ok=True)
    paths=(Path(__file__),*(ROOT/'src/odm_sim'/p for p in ('r13_storage_chain.py','r13_wound_geometry.py','r13_spatial_ale.py')))
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    rows=[]
    for dt in (1e-4,5e-5,2.5e-5):
        rows.append(trial(dt)); print(json.dumps({'dt':dt,'elapsed_s':rows[-1]['elapsed_s'],'failure':rows[-1]['failure']}),flush=True)
    changes=[float(np.max(abs(np.array(a['trace'][-1]['v'])-np.array(b['trace'][-1]['v'])))) for a,b in zip(rows,rows[1:])]
    model,start=fixture()
    gates={'no_domain_failure':all(r['failure'] is None for r in rows),
           'energy_under_1e_7_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-7,
           'momentum_under_1e_8':max(max(t['momentum_errors']) for r in rows for t in r['trace'])<1e-8,
           'constraint_gap_under_1e_9_m':max(t['gap'] for r in rows for t in r['trace'])<1e-9,
           'constraint_speed_under_1e_8_m_s':max(t['speed_error'] for r in rows for t in r['trace'])<1e-8,
           'constraint_work_under_1e_9_J':max(abs(t['constraint_work']) for r in rows for t in r['trace'])<1e-9,
           'material_inventory':all(t['material_mass']==model.cable.density*model.cable.length for r in rows for t in r['trace']),
           'actual_payout':all(r['trace'][-1]['q'][15]<start.q[15] for r in rows),
           'refinement':changes[-1]<max(1e-10,changes[0]*.3),
           'sources_unchanged':hashes=={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    report={'checkpoint':'R13.d closed storage-chain reference only','R13_complete':False,'gates':gates,'passed':all(gates.values()),'rows':rows,
            'velocity_changes':changes,'configuration':{'cable':vars(model.cable),'storage':vars(model.storage),'offset':model.storage_offset,'core_inertia':model.storage_core_inertia},'sources':hashes}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('rows','configuration','sources')}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)

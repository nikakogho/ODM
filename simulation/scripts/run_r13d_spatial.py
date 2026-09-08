"""Closed 3D finite-arc ALE reference; does not seal R13 integration."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_spatial_ale as m


def fixture(order=8):
    arc=.05*np.pi/2/1.01; model=m.Model(length=float(2+arc),quadrature_order=order)
    q=(.05,-1.01,0.,0.,0.,0.,-1.01,.05,0.,0.,0.,0.,1.,float(1+arc),0.)
    v=np.zeros(15); v[12:14]=.01; v[9:12]=(.02,-.01,.03)
    return model,m.State(q,tuple(map(float,v)))


def trial(dt,order=8):
    model,state=fixture(order); initial=m.evaluate(model,state); start=time.perf_counter(); trace=[]
    for i in range(round(.001/dt)+1):
        row=m.evaluate(model,state)
        trace.append({'time':state.time,'q':state.q,'v':state.v,
                      'energy_error':row['energy']-state.work-initial['energy'],
                      'momentum_errors':[float(np.linalg.norm(b-a)) for a,b in zip(initial['momenta'],row['momenta'])],
                      'minimum_normal_per_length':row['minimum_normal_per_length']})
        if i<round(.001/dt): state=m.step(model,state,dt)
    return {'dt':dt,'quadrature_order':order,'elapsed_s':time.perf_counter()-start,'configuration':vars(model),'trace':trace}


if __name__=='__main__':
    out=ROOT/'results/r13d-spatial'; out.mkdir(parents=True,exist_ok=True)
    paths=(Path(__file__),ROOT/'src/odm_sim/r13_spatial_ale.py')
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    rows=[trial(dt) for dt in (1e-4,5e-5,2.5e-5)]; quadrature=[trial(5e-5,n) for n in (4,16)]
    errors=[max(abs(t['energy_error']) for t in r['trace']) for r in rows]
    changes=[float(np.max(abs(np.array(a['trace'][-1]['v'])-np.array(b['trace'][-1]['v'])))) for a,b in zip(rows,rows[1:])]
    quad_error=float(np.max(abs(np.array(quadrature[0]['trace'][-1]['v'])-np.array(quadrature[1]['trace'][-1]['v']))))
    gates={'energy_under_1e_7_J':max(errors)<1e-7,
           'momentum_under_1e_9':max(max(t['momentum_errors']) for r in rows for t in r['trace'])<1e-9,
           'timestep_refinement':changes[-1]<max(1e-10,changes[0]*.2),
           'quadrature_velocity_under_1e_7':quad_error<1e-7,
           'contact_retained':min(t['minimum_normal_per_length'] for r in rows for t in r['trace'])>0.,
           'sources_unchanged':hashes=={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    report={'checkpoint':'R13.d closed spatial finite-arc reference only','R13_complete':False,'gates':gates,'passed':all(gates.values()),
            'energy_errors':errors,'velocity_changes':changes,'quadrature_velocity_change':quad_error,'rows':rows,'quadrature':quadrature,'sources':hashes}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig=plt.figure(figsize=(12,4.5)); ax=fig.add_subplot(121,projection='3d')
    model,_=fixture(); q=np.array(rows[-1]['trace'][-1]['q'])
    for side in ('feed','active'):
        points=np.array([m.outer_point(model,q,u,side)[0] for u in np.linspace(0,1,50)])
        ax.plot(*points.T,label=side)
    points=np.array([m.arc_point(model,q,u)[0] for u in np.linspace(0,1,50)])
    ax.plot(*points.T,label='finite arc',linewidth=3)
    ax.set(xlabel='x (m)',ylabel='y (m)',zlabel='z (m)',title='Saved physical geometry at 1 ms')
    ax.set_zlim(-.1,.1); ax.legend(fontsize=8)
    ax=fig.add_subplot(122)
    for row in rows:
        ax.plot([1000*t['time'] for t in row['trace']],[t['energy_error'] for t in row['trace']],label=f"dt={row['dt']*1e6:g} us")
    ax.set(xlabel='time (ms)',ylabel='closed energy residual (J)',title='Numerical error, not physical heat'); ax.legend()
    fig.suptitle('R13.d reference: closed moving rope + translating/rotating guide; no storage or traction yet')
    fig.tight_layout(); fig.savefig(out/'spatial-reference.png',dpi=150); plt.close(fig)
    print(json.dumps({k:v for k,v in report.items() if k not in ('rows','quadrature','sources')}))
    raise SystemExit(0 if report['passed'] else 1)

"""Ideal frictionless point-guide experiment with solved, not prescribed, feed.

The zero-work closure is a limiting benchmark, not a friction/contact model.
"""
import hashlib
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import stage12a3_guide_boundary as g


def main():
    out=ROOT/'results/stage_12a3/guide'; out.mkdir(parents=True,exist_ok=True)
    paths=[Path(__file__),ROOT/'src/odm_sim/stage12a3_guide_boundary.py',ROOT/'src/odm_sim/stage12a3_ale_cable.py']
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    sources={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    rows=[]; material=g.a.Material(); guide_global=.516
    def exact(s,time): return 1.03*s+.001*math.sin(math.pi*s)*math.cos(math.pi*material.c*time)
    for n in (16,32,64,128):
        def initial(lo,hi):
            ds=(hi-lo)/n
            return g.a.State(lo,hi,tuple((exact(lo+(i+1)*ds,0)-exact(lo+i*ds,0))/ds for i in range(n)),(0.,)*n,exact(lo,0)-guide_global)
        left=initial(0,.5); right=initial(.5,1); count=400*n//16; dt=.04/count
        max_power=max_gap=max_momentum=0.; samples=[]
        for tick in range(count):
            common=g.a.face(material,(left.stretches[-1],left.velocities[-1]),(right.stretches[0],right.velocities[0]),0)
            # Equal stretch/tension across a frictionless guide, v+w*lambda=0.
            w=-common['velocity']/common['stretch']
            cut=left.b+dt*w
            left,right,row=g.step(material,left,right,dt=dt,new_cut=cut)
            max_power=max(max_power,abs(row['required_guide_power'])); max_gap=max(max_gap,row['guide_position_error'])
            max_momentum=max(max_momentum,row['momentum_residual'])
            if (tick+1)%(count//100)==0: samples.append({'time':(tick+1)*dt,'solved_cut':cut,'power':row['required_guide_power']})
        lo,hi=0.,1.
        for _ in range(60):
            mid=(lo+hi)/2
            if exact(mid,.04)<guide_global: lo=mid
            else: hi=mid
        cut_error=abs(left.b-(lo+hi)/2)
        error=max(abs(x-(exact(state.a+i*state.ds,.04)-guide_global)) for state in (left,right) for i,x in enumerate(state.positions))
        rows.append({'cells_per_span':n,'maximum_power_w':max_power,'maximum_guide_gap_m':max_gap,
            'maximum_momentum_residual_n_s':max_momentum,'final_cut_error_m':cut_error,
            'final_position_error_m':error,'final_solved_cut_m':left.b,'samples':samples})
    # Continue the finest case through two autonomous feed reversals.
    reversals=0; previous_sign=1 if w>0 else -1; cycle_power=max_power
    for _ in range(2*count):
        common=g.a.face(material,(left.stretches[-1],left.velocities[-1]),(right.stretches[0],right.velocities[0]),0)
        w=-common['velocity']/common['stretch']; sign=1 if w>0 else -1
        if sign!=previous_sign: reversals+=1
        previous_sign=sign
        left,right,row=g.step(material,left,right,dt=dt,new_cut=left.b+dt*w)
        cycle_power=max(cycle_power,abs(row['required_guide_power']))
    cycle_error=max(abs(x-(exact(state.a+i*state.ds,.12)-guide_global)) for state in (left,right) for i,x in enumerate(state.positions))
    gates={'passive_power_below_1e_minus_10':all(r['maximum_power_w']<1e-10 for r in rows),
        'stationary_guide_below_1e_minus_10':all(r['maximum_guide_gap_m']<1e-10 for r in rows),
        'momentum_below_1e_minus_10':all(r['maximum_momentum_residual_n_s']<1e-10 for r in rows),
        'cut_and_geometry_refine':all(b['final_cut_error_m']<.7*a['final_cut_error_m'] and b['final_position_error_m']<.7*a['final_position_error_m'] for a,b in zip(rows,rows[1:])),
        'finest_cut_and_geometry_below_30_micrometres':max(rows[-1]['final_cut_error_m'],rows[-1]['final_position_error_m'])<3e-5,
        'autonomous_reversals':reversals>=2 and cycle_power<1e-10 and cycle_error<1e-4,
        'sources_unchanged':all(sha(ROOT/p)==h for p,h in sources.items())}
    report={'passed':all(gates.values()),'gates':gates,'refinements':rows,'sources':sources,
            'scope':'ideal frictionless massless point guide, straight taut spans, no reel or human',
            'feed_prescribed':False,'timeline_enabled':False,'cycle_duration':.12,
            'autonomous_reversals':reversals,'cycle_maximum_power_w':cycle_power,'cycle_position_error_m':cycle_error}
    (out/'passive-guide.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'finest':{k:v for k,v in rows[-1].items() if k!='samples'}}))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())

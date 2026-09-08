"""Finite-radius geometry, transient contact and global balance refinement."""
import hashlib
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r02_finite_guide as m


def main():
    out=ROOT/'results/r02'; out.mkdir(parents=True,exist_ok=True)
    guide=m.Guide(); material=m.g.a.Material(); end_arc=.5+guide.length/1.03; end=end_arc+.5
    paths=[Path(__file__),ROOT/'src/odm_sim/r02_finite_guide.py']; sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    sources={p.relative_to(ROOT).as_posix():sha(p) for p in paths}; rows=[]
    for n in (8,16,32,64):
        states=[]
        for lo,hi,origin in ((0,.5,-.515),(.5,end_arc,0),(end_arc,end,0)):
            h=(hi-lo)/n
            states.append(m.g.a.State(lo,hi,(1.03,)*n,tuple(.01*math.sin(math.pi*(lo+(i+.5)*h)/end) for i in range(n)),origin))
        count=100*n//8; dt=.01/count; states=tuple(states); energy=sum(s.inventory(material)['energy'] for s in states); work=loss=0
        for _ in range(count):
            states,contact=m.advance(guide,material,states,dt); work+=contact['external_energy_input']; loss+=contact['numerical_energy_defect']
        k=math.pi/end
        def exact(s): return 1.03*s+.01/(material.c*k)*math.sin(k*s)*math.sin(material.c*k*.01)
        errors=[]
        for state,origin in zip(states,(.515,.515,.515+guide.length)):
            errors.extend(abs(x-(exact(state.a+i*state.ds)-origin)) for i,x in enumerate(state.positions))
        points=contact['points']; polygon=sum(m.g.p.norm(m.g.p.sub(b,a)) for a,b in zip(points,points[1:]))
        rows.append({'cells_per_span':n,'position_error':max(errors),'polygon_length_error':abs(polygon-guide.length),
            'normal_force':contact['force_on_cable'],'normal_work':contact['normal_work_rate'],
            'energy_residual':abs(energy+work-loss-sum(s.inventory(material)['energy'] for s in states)),
            'arc_mass':contact['arc_mass'],'minimum_normal_per_length':contact['minimum_normal_per_length'],
            'points':points,'minimum_radius_error':max(abs(m.g.p.norm(p)-guide.radius) for p in points)})
    gates={'position_refines':all(b['position_error']<.8*a['position_error'] for a,b in zip(rows,rows[1:])),
        'polygon_refines':all(b['polygon_length_error']<.3*a['polygon_length_error'] for a,b in zip(rows,rows[1:])),
        'finest_position_below_10_micrometres':rows[-1]['position_error']<1e-5,
        'nonadhesive_contact':all(r['minimum_normal_per_length']>0 for r in rows),
        'energy_and_normal_work':all(max(abs(r['normal_work']),r['energy_residual'])<1e-10 for r in rows),
        'radius_constraint':all(r['minimum_radius_error']<1e-12 for r in rows),
        'sources_unchanged':all(sha(ROOT/p)==h for p,h in sources.items())}
    report={'checkpoint':'R02','passed':all(gates.values()),'gates':gates,'refinements':rows,'sources':sources,
        'contact_loss_dynamics':'guarded, detached trajectory deferred to R10/R11','bending_stiffness':0,'person_timeline_enabled':False}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'errors':[r['position_error'] for r in rows]}))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())

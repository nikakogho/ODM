"""Sliding evolution and separate static-force feasibility, not hybrid seal."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_reference_solver as solver
from simulation.src.odm_sim import r13_static_traction as static
chain=solver.sliding.chain


def fixture():
    storage=chain.winding.Helix(density=.2); stored=4*np.pi*storage.arc_per_radian
    feed=.3/1.02; arc=.05*np.pi/2/1.02
    cable=chain.spatial.Model(length=float(stored+feed+arc+1.),density=.2,rotor_inertia=.0001)
    p,_=chain.winding.point(storage,float(stored))
    model=chain.Model(cable,storage,storage_offset=(.05-storage.radius,-.3,float(-p[2])))
    q=np.zeros(17); q[6:9]=(-1.02,.05,0.); q[12]=stored+feed; q[13]=q[12]+arc; q[15]=stored; q[16]=-4*np.pi
    v=np.zeros(17); v[14]=5.
    return model,solver.sliding.State(chain.consistent_state(model,q,v))


if __name__=='__main__':
    out=ROOT/'results/r13d-traction'; out.mkdir(parents=True,exist_ok=True)
    names=('r13_reference_solver.py','r13_sliding_traction.py','r13_static_traction.py','r13_storage_chain.py','r13_spatial_ale.py','r13_wound_geometry.py','r13_taut_quadrature.py','r13_arc_material.py')
    paths=(Path(__file__),*(ROOT/'src/odm_sim'/name for name in names))
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    model,start=fixture(); rows=[]
    for tolerance in (1e-7,1e-9,1e-11):
        try:
            final,report=solver.advance(model,start,.02,settings=solver.Settings(rtol=tolerance,atol=tolerance*1e-3,max_step=.0005),save_trace=True)
            report.update({'failure':None,'final_q':final.mechanical.q,'final_v':final.mechanical.v,'friction_heat':final.friction_heat})
        except Exception as exc:
            report={'rtol':tolerance,'failure':f'{type(exc).__name__}: {exc}','note':'No completed final state returned; do not infer an accepted trajectory.'}
        rows.append(report); print(json.dumps({k:v for k,v in report.items() if k not in ('trace','final_q','final_v')}),flush=True)
    short,short_report=solver.advance(model,start,.001,settings=solver.Settings(rtol=1e-11,atol=1e-13,max_step=.0001))
    fixed=start; clock=time.perf_counter()
    for _ in range(100): fixed=solver.sliding.step(model,fixed,1e-5)
    fixed_report={'elapsed_s':time.perf_counter()-clock,'steps':100,'dt':1e-5,'max_velocity_difference':float(np.max(abs(np.array(short.mechanical.v)-np.array(fixed.mechanical.v)))),
                  'heat_difference':short.friction_heat-fixed.friction_heat,'adaptive_report':short_report}
    rest=chain.consistent_state(model,start.mechanical.q); smodel,rest=chain.refine_arc(model,rest,2); base=chain.evaluate(smodel,rest)
    balanced=-base['mass']@base['acceleration']; feasibility=[]
    for load in (0.,.1,1.,3.,10.):
        for capacity in (0.,.01,.1):
            force=balanced.copy(); force[12]-=load; force[13]-=load
            results=[static.solve(smodel,rest,.5,capacity,force,method=method) for method in ('highs-ds','highs-ipm')]
            feasibility.append({'material_generalized_load_each':load,'brake_capacity':capacity,'feasible':[r['feasible'] for r in results],
                                'residuals':[r.get('sticking_acceleration_residual') for r in results],'brake_torques':[r.get('brake_torque') for r in results]})
    complete=all(r['failure'] is None for r in rows)
    changes=[float(np.max(abs(np.array(a['final_v'])-np.array(b['final_v'])))) for a,b in zip(rows,rows[1:])] if complete else []
    gates={'long_runs_complete':complete,'energy_under_1e_7_J':complete and max(abs(r['energy_error']) for r in rows)<1e-7,
           'constraint_gap_under_1e_8_m':complete and max(r['constraint_gap'] for r in rows)<1e-8,
           'tolerance_refinement':complete and changes[-1]<max(1e-8,changes[0]*.3),
           'positive_sliding_heat':complete and all(r['friction_heat']>0 for r in rows),
           'fixed_adaptive_velocity_under_1e_6':fixed_report['max_velocity_difference']<1e-6,
           'static_methods_agree':all(r['feasible'][0]==r['feasible'][1] for r in feasibility),
           'both_feasible_and_infeasible_cases':any(r['feasible'][0] for r in feasibility) and any(not r['feasible'][0] for r in feasibility),
           'sources_unchanged':hashes=={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    report={'checkpoint':'R13.d separate sliding and static references','R13_complete':False,'hybrid_transition_complete':False,'gates':gates,'passed':all(gates.values()),
            'rows':rows,'velocity_changes':changes,'fixed_reference':fixed_report,'static_cases':feasibility,'sources':hashes,
            'configuration':{'cable':vars(model.cable),'storage':vars(model.storage),'offset':model.storage_offset,'core_inertia':model.storage_core_inertia}}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'velocity_changes':changes}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)

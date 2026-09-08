"""Isolated removal of redundant material assembly; production untouched."""
from dataclasses import replace
import argparse
import hashlib
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_coulomb_traction as contact,r13_powered_material as powered
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.probe_r13d_stiff_supported import fixture
from simulation.scripts.run_regression import manifest


def kinematics(model,state,configuration):
    if configuration.order<model.arc_degree+1: raise contact.EnergyError('underresolved Coulomb contact field')
    q=np.array(state.q); v=np.array(state.v)
    sampled=replace(model,cable=replace(model.cable,quadrature_order=configuration.order))
    ports=contact.sliding.ports(sampled,state)
    incidence=np.column_stack([p['incidence'] for p in ports]+[np.eye(len(q))[:,14]])
    normal=np.r_[[p['normal_constant'] for p in ports],1.]
    normal_acceleration=np.vstack(([p['normal_acceleration'] for p in ports],np.zeros(len(q))))
    weights=np.array([p['length_weight'] for p in ports])
    static_caps=np.r_[configuration.mu_static*weights,configuration.brake_torque]
    kinetic_caps=np.r_[configuration.mu_kinetic*weights,configuration.brake_torque]
    epsilon=1e-25; nodes=contact.sliding.chain.spatial.quadrature(configuration.order)[0]
    target=np.r_[[-float((contact.static.incidence(model,q.astype(complex)+1j*epsilon*v,u).imag/epsilon)@v) for u in nodes],0.]
    return {'incidence':incidence,'normal_constant':normal,'normal_acceleration':normal_acceleration,
            'static':static_caps,'kinetic':kinetic_caps,'target':target}


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args(); out=args.output
    if out.exists(): raise SystemExit('Refusing to overwrite contact benchmark')
    out.mkdir(parents=True); before=manifest(); original=contact.system; rows=[]
    for cells in (1,2):
        model,state=fixture(cells); selected=powered.evaluate(model,state)['modes']; timings={False:[],True:[]}; difference=[]
        for _ in range(4):
            result={}
            for enabled in (False,True):
                contact.system=kinematics if enabled else original
                begin=time.perf_counter(); result[enabled]=powered.evaluate(model,state,selected=selected)
                timings[enabled].append(time.perf_counter()-begin)
            difference.append(max(float(np.max(abs(result[False][k]-result[True][k]))) for k in ('acceleration','contact_forces')))
        rows.append({'cells':cells,'maximum_difference':max(difference),'baseline_median_s':float(np.median(timings[False])),
                     'candidate_median_s':float(np.median(timings[True])),'baseline_acceleration':result[False]['acceleration'],
                     'raw_timings':{'baseline':timings[False],'candidate':timings[True]}})
        contact.system=original
    report={'rows':rows,'sources_unchanged':before==manifest(),'source_manifest':before,
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Isolated candidate only; production/contact events not changed or qualified.'}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8'); print(dumps(rows))

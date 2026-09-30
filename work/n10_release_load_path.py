"""Recover actual hidden support reactions at the saved guide-release boundary.

Algebraic evaluation of the existing mechanics, not another trajectory, an
actuator join, or a gas-recoil bound. Separates dominant missing load paths
from secondary static mass corrections without qualifying omitted dynamics.
"""
import argparse,hashlib,json
from dataclasses import replace
from pathlib import Path
import numpy as np
from scripts import n07_mission as mission,artifact_json


def constrain(M,free,G,target):
    response=np.linalg.solve(M,G)
    force=np.linalg.solve(G.T@response,target-G.T@free)
    acceleration=free+response@force
    if np.max(abs(G.T@acceleration-target))>1e-7:raise ValueError('Constraint residual')
    return acceleration,force


def run(parent,output):
    if output.exists():raise ValueError('Fresh load-path review required')
    before=mission.sources();c,m,base,s,memory,mc,control,env,fixed,*_=mission.unpack(parent)
    if control['phase']!='lift' or fixed:raise ValueError('Actual free-release checkpoint required')
    a=mission.a;m=replace(m,numerical_backend='reference');q=np.array(s.drive.q);v=np.array(s.drive.v)
    M,mob,G,free,target=a.h.system(m,s.drive,env,())
    # Compare the same physical state with/without its explicit supports.
    locks=mission.constraints(m,{**mc,'support_mode':'guided'},'lift')
    supported,loads=constrain(M,free,np.column_stack((G[:,0],np.eye(len(q))[:,locks])),np.r_[target[0],np.zeros(len(locks))])
    released,clutch=constrain(M,free,G[:,:1],target[:1])
    qforce=np.zeros(len(q));qforce[list(locks)]=loads[1:]
    carrier_torque=np.linalg.solve(a.w.rotation(q[3:6])[1].T,qforce[3:6])
    n=len(q);person_torque=np.linalg.solve(a.w.rotation(q[n-5:n-2])[1].T,qforce[n-5:n-2])
    def angular(index):
        phi=q[index:index+3];rate=v[index:index+3];R,J=a.w.rotation(phi)
        Jdot=a.w.rotation(phi.astype(complex)+1j*1e-25*rate)[1].imag/1e-25
        return J@released[index:index+3]+Jdot@rate
    gas=sum(r['mass_kg'] for r in c['input']['package']['components'] if r['group']=='pneumatic_gas')
    rows=c['input']['package']['components'];P=np.array(a.build(c['input'])[3]['carrier_principal_to_assembly'])
    forces=mission.strap_observations(m,base,q,v)
    result=dict(scope=__doc__,time_s=s.drive.time,source_manifest=before,
        input_sources={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (parent,Path(__file__))},
        required_carrier_support_force_N=qforce[:3].tolist(),required_carrier_support_torque_Nm=carrier_torque.tolist(),
        required_person_support_force_N=qforce[n-8:n-5].tolist(),required_person_support_torque_Nm=person_torque.tolist(),
        carrier_free_angular_acceleration_rad_s2=angular(3).tolist(),person_free_angular_acceleration_rad_s2=angular(n-5).tolist(),
        supported_clutch_torque_Nm=float(loads[0]),released_clutch_torque_Nm=float(clutch[0]),
        sticking_capacity_valid=bool(max(abs(loads[0]),abs(clutch[0]))<=mc['clutch_capacity_Nm']),
        cradle_forces_N=env.contacts(q,v)[3],strap_tensions_N=[r['tension_N'] for r in forces],
        initial_gas_mass_kg=gas,entire_gas_weight_N=gas*9.81,
        static_gas_mass_scope='Weight only. This is NOT an upper bound on jet impulse, pipe momentum or transient angular response.',
        physical_detail_decision='Resolve line pickup, supported-to-free transfer and harness/contact geometry before using finer actuator or cable results to claim a wearable pass.',
        joins_remaining=['finite tooth/coil/limiter ownership','moving gas mass and spatial momentum','actual single-layer/guide route instead of equivalent external outlet'],
        sources_unchanged=before==mission.sources(),complete_device_qualified=False)
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('source_manifest','input_sources')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.parent,a.output)

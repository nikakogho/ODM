"""Static external-wrench audit of the source-verified direct equilibrium."""
from dataclasses import replace
from pathlib import Path
import argparse,json,hashlib
import numpy as np
from scripts import n09_direct_checkpoint as cp,n09_support_balance as balance,artifact_json


def main():
    p=argparse.ArgumentParser();p.add_argument('--initial',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh audit required')
    c,m,e,s,_,_,_,_,report=cp.unpack(cp.from_initial_receipt(json.loads(args.initial.read_text())))
    mm=m.mechanical;q=np.array(s.drive.q);mass=report['total_mass_kg'];hook=7+3*(mm.cells-1)
    zero=replace(mm,gravity=(0.,0.,0.));base=cp.a.w.potential(zero,q)
    # Gravity enters linearly. Subtract identical elastic storage; all owned
    # dry, helix, moving-carriage, person and distributed line masses remain.
    moment=np.array([base-cp.a.w.potential(replace(mm,gravity=tuple(np.eye(3)[i])),q) for i in range(3)])
    com=moment/mass
    receiver=e.base.springs[-1].evaluate(mm,q,np.zeros(mm.size))[0][hook:hook+3]
    result=balance.external_balance(com,mass,mm.gravity,q[hook:hook+3],receiver)
    result.update(center_of_mass_m=com,total_mass_kg=mass,receiver_attachment_m=q[hook:hook+3],receiver_force_N=receiver,
        required_static_support_moment_magnitude_Nm=float(np.linalg.norm(result['required_static_support_moment_about_com_Nm'])),
        horizontal_offset_m=float(np.linalg.norm((q[hook:hook+3]-com)[[0,2]])),
        source_receipt_sha256=hashlib.sha256(args.initial.read_bytes()).hexdigest(),sources=cp.sources(),scope=__doc__,
        interpretation='A nonzero external moment prevents this pose being a free static equilibrium. It predicts initial angular-momentum change, not eventual tipping angle or instability by itself.')
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:v for k,v in artifact_json.normalize(result).items() if k!='sources'},flush=True)


if __name__=='__main__':main()

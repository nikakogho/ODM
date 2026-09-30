"""Local conservative stiffness of the new free suspension, not global stability."""
import argparse,hashlib,json
from dataclasses import replace
from pathlib import Path
import numpy as np
from scipy.linalg import eigh
from scripts import n04_model as a,artifact_json


def run(source,output):
    if output.exists():raise ValueError('Fresh modal diagnostic required')
    c=json.loads((source/'input.json').read_bytes());m,e,s,_=a.build(c,backend='reference');q=np.array(s.drive.q);n=len(q)
    ids=np.array([i for i in range(n) if i not in (6,7,8,9)])
    M,_,_,_,_=a.h.system(m,s.drive,e,());mass=M[np.ix_(ids,ids)];rows=[]
    def force(q):
        MM,_,_,free,_=a.h.system(m,replace(s.drive,q=tuple(q)),e,())
        return (MM@free)[ids]
    for step in (2e-6,1e-6):
        K=np.zeros((len(ids),len(ids)))
        for j,i in enumerate(ids):
            d=np.zeros(n);d[i]=step;K[:,j]=-(force(q+d)-force(q-d))/(2*step)
        eig=eigh((K+K.T)/2,mass,eigvals_only=True)
        rows.append(dict(step=step,tangent=K,eigenvalues_per_s2=eig,symmetry_error=float(np.max(abs(K-K.T))),
                         oscillation_frequencies_Hz=np.sqrt(np.maximum(eig,0))/(2*np.pi)))
    delta=float(np.max(abs(np.array(rows[0]['eigenvalues_per_s2'])-np.array(rows[1]['eigenvalues_per_s2']))))
    checks=dict(no_negative_mode=all(min(r['eigenvalues_per_s2'])> -1e-5 for r in rows),
        reciprocal=all(r['symmetry_error']<1e-3 for r in rows),step_comparison=delta<1e-3)
    result=dict(scope=__doc__,checks=checks,passed=all(checks.values()),rows=rows,
        maximum_eigenvalue_difference=delta,active_coordinates=ids,brake_locked_length=True,world_anchor_fixed=True,
        person_and_carrier_unconstrained=True,asymptotic_stability_claim=False,neutral_modes_allowed=True,
        limits='Undamped small perturbations about this synthetic equilibrium only. Neutral yaw/drive modes do not prove return to a unique pose. Rigid frame, equivalent cable route and ideal brake remain reductions.',
        sources={**a.source_manifest(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source/'input.json',Path(__file__))}})
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(dict(checks=checks,eigenvalues=rows[-1]['eigenvalues_per_s2'],max_difference=delta,symmetry=[r['symmetry_error'] for r in rows]),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.output)

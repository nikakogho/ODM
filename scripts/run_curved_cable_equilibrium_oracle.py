"""Compare independent static continuum fixtures with the unmodified ALE RHS."""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import ale_flux_reel as original
from scripts.curved_cable_equilibrium_oracle import sample
from scripts.run_selected_regression import sources


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():parser.error('Fresh output required')
    before=sources();rows=[]
    for name,ea,rho,length,traction in (
        ('assumed-stiff-oblique',2.5e6,.015,1.,[600.,800.,0.]),
        ('soft-curved-oracle',10000.,.2,3.,[1.,-2.,1.])):
        for n in (8,16,32,64):
            data=sample(ea,rho,length,n,traction,[0.,-9.81,0.])
            m=original.Model(material=original.f.Material(ea=ea,density=rho),cells=n,gravity=(0.,-9.81,0.))
            y=original.initial(m,length=length,speed=0.)
            y[8:11]=data['positions'][-1];y[14:14+3*n]=data['gradients'].ravel()
            dy,row=original.evaluate(m,y)
            norm=np.linalg.norm(data['gradients'],axis=1)
            rows.append(dict(case=name,cells=n,minimum_continuum_tension_N=data['minimum_tension_N'],
                minimum_cell_average_strain=float(min(norm-1)),
                maximum_cable_acceleration_m_s2=float(max(np.linalg.norm(dy[14+3*n:].reshape(n,3),axis=1))),
                maximum_gradient_rate_per_s=float(max(np.linalg.norm(dy[14:14+3*n].reshape(n,3),axis=1))),
                closure_m=float(np.linalg.norm(row['closure'])),
                endpoint_traction_error_N=float(max(np.linalg.norm(row['endpoint_tractions']-data['face_tractions'][[0,-1]],axis=1)))))
    result=dict(sources_unchanged=before==sources(),source_manifest=before,cases=rows,
        scope='Static continuum oracle and unmodified scalar ALE diagnostic, not corrected 3D dynamics. Endpoint bodies are not supported in this cable-only diagnostic. Cell-average constitutive stress need not equal average continuum stress.')
    args.output.mkdir(parents=True)
    (args.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(rows,indent=2))
    if not result['sources_unchanged']:raise RuntimeError('Sources changed')

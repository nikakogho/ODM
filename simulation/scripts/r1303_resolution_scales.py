"""Diagnostic scales, not a convergence certificate or a material calibration."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import eigsh

ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import r13_penalty_jacobian_probe as geometry
from simulation.scripts.run_regression import manifest


def band_matrix(band):
    band=np.asarray(band,dtype=float)
    if band.ndim!=2 or band.shape[0]!=11 or not np.all(np.isfinite(band)):
        raise ValueError('Finite eleven-row band required')
    n=band.shape[1]; r,c=np.indices(band.shape); r=r+c-5
    keep=(r>=0)&(r<n)
    return sparse.csc_matrix((band[keep],(r[keep],c[keep])),shape=(n,n))


def scales(mesh,radius,tension,stiffness,density,ea):
    if isinstance(mesh,bool) or not isinstance(mesh,int) or mesh<3 or any(not np.isfinite(v) or v<=0 for v in (radius,tension,stiffness,density,ea)):
        raise ValueError('Positive physical scales and integer mesh >= 3 required')
    # Stable equivalent of R*(1-cos(pi/N)). Pitch is excluded from this radial scale.
    sagitta=2*radius*np.sin(np.pi/(2*mesh))**2
    penetration=tension/(radius*stiffness)
    return dict(chord_sagitta_m=float(sagitta),continuum_penetration_scale_m=penetration,
                sagitta_to_penetration=float(sagitta/penetration),
                axial_wave_speed_m_s=float(np.sqrt(ea/density)),
                normal_oscillator_frequency_rad_s=float(np.sqrt(stiffness/density)))


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--fixture',type=Path,required=True); p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    raw=a.fixture.read_bytes(); before=manifest(); rows=[]
    for f in json.loads(raw)['rows']:
        x=np.array(f['positions']); rest=np.array(f['reference_lengths']); mass=np.zeros(len(x))
        mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest; mass[[0,-1]]+=.01
        K=-band_matrix(geometry.conservative(x,rest,2.5e6,1e9,.0325))[3:,3:]
        D=sparse.diags(1/np.sqrt(np.repeat(mass[1:],3))); A=D@K@D
        asym=A-A.T; symmetry=float(np.max(abs(asym.data))) if asym.nnz else 0.
        # Positive largest eigenvalue only: this is not a proof of equilibrium stability.
        values,vectors=eigsh((A+A.T)*.5,k=1,which='LA',v0=np.ones(A.shape[0]),tol=1e-8)
        value=float(values[0]); vector=vectors[:,0]
        residual=float(np.linalg.norm(A@vector-value*vector)/max(abs(value),1.))
        rows.append(dict(mesh=f['mesh'],**scales(f['mesh'],.0325,40.,1e9,.015,2.5e6),
                         largest_conservative_frequency_rad_s=float(np.sqrt(max(value,0))),
                         eigenpair_relative_residual=residual,mass_scaled_symmetry_absolute=symmetry,
                         minimum_reference_length_m=float(min(rest))))
    result=dict(rows=rows,sources_unchanged=before==manifest(),source_manifest=before,
                fixture_sha256=hashlib.sha256(raw).hexdigest(),fixture_unchanged=raw==a.fixture.read_bytes(),
                scope='Provisional benchmark scales and conservative linearization at the prepared state. No frictional eigenanalysis; no stability proof, trajectory error bound, or measured rope stiffness. Static preparation already compensates part of the chord offset.')
    a.output.mkdir(parents=True); (a.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    (a.output/'input-fixture.json').write_bytes(raw)
    print(json.dumps(dict(rows=rows,sources_unchanged=result['sources_unchanged']),indent=2))


if __name__=='__main__': main()

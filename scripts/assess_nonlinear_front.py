"""Diagnostic norms and locations; does not replace a failed acceptance gate."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np


def assess(directory):
    rows=[];inputs={}
    for sign in (-1,1):
        for n in (128,256):
            paths=[directory/f'{sign}-{k}-1.0.json' for k in (n,2*n)]
            data=[json.loads(p.read_text()) for p in paths]
            inputs.update({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
            g=np.asarray(data[0]['g']);fine=np.asarray(data[1]['g']);d=g-fine.reshape(n,2,3).mean(axis=1)
            index=np.unravel_index(abs(d).argmax(),d.shape);i=int(index[0]);h=2/n
            coarse_stress=100*np.maximum(0,np.linalg.norm(g,axis=1)-1)
            fine_stress=100*np.maximum(0,np.linalg.norm(fine,axis=1)-1)
            rows.append(dict(sign=sign,coarse_cells=n,maximum_gradient_difference=float(abs(d).max()),maximum_at_material_coordinate=(i+.5)*h,maximum_component=int(index[1]),coarse_strain_at_max=float(np.linalg.norm(g[i])-1),fine_strains_at_max=(np.linalg.norm(fine[2*i:2*i+2],axis=1)-1).tolist(),mean_gradient_norm_difference=float(np.linalg.norm(d,axis=1).mean()),maximum_reconstructed_position_difference=float(abs(h*np.cumsum(d,axis=0)).max()),coarse_peak_tension=float(coarse_stress.max()),fine_peak_tension=float(fine_stress.max()),peak_tension_difference=float(abs(coarse_stress.max()-fine_stress.max())),mean_tension_difference=float(abs(coarse_stress-fine_stress.reshape(n,2).mean(axis=1)).mean())))
    return dict(rows=rows,inputs=inputs,scope='Post-failure diagnostic, no changed thresholds and no acceptance result. Integrated-position and mean norms are not peak/front accuracy.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);q=p.parse_args()
    if q.output.exists():p.error('Fresh output required')
    result=assess(q.input);result['source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();q.output.parent.mkdir(parents=True,exist_ok=True);q.output.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

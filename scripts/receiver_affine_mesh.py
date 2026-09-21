"""Fresh mesh inputs from an explicitly assumed affine cable field.

Not a live-state remesher: no clocks, event/energy ledgers or controller history
are converted. Non-affine data are refused rather than smoothed into a new case.
"""
import argparse
import copy
from dataclasses import asdict,replace
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_initial_state as initial,receiver_design_inputs as inputs,artifact_json


def affine_samples(values,count):
    a=np.asarray(values,dtype=float)
    if a.ndim!=2 or a.shape[1]!=3 or len(a)<2 or not np.all(np.isfinite(a)):
        raise ValueError('Finite vector cell averages required')
    if type(count) is not int or not 2<=count<=512:raise ValueError('Integer mesh count from 2 to 512 required')
    x=(np.arange(len(a))+.5)/len(a)-.5
    center=a.mean(axis=0);slope=(a[-1]-a[0])/(x[-1]-x[0])
    residual=float(np.max(abs(a-(center+x[:,None]*slope))))
    if residual>1e-12:raise ValueError('Only explicitly affine fresh cable fields supported')
    out=center+((np.arange(count)+.5)/count-.5)[:,None]*slope
    return out,dict(residual=residual,mean=center.tolist(),slope_per_normalized_length=slope.tolist())


def refine(design,doc,count):
    model,_=inputs.parse(artifact_json.dumps(design).encode())
    initial.parse(artifact_json.dumps(doc).encode(),model)
    old=model.base.drive.mechanical
    if type(count) is not int or not old.cells<count<=512:raise ValueError('Strictly finer bounded integer mesh required')
    new_design=copy.deepcopy(design);new_doc=copy.deepcopy(doc);reports={}
    for key in ('cable_gradients','cable_material_velocity_m_s'):
        if doc['provenance'][key]['status']!='assumed':
            raise ValueError('Affine reconstruction must not overwrite measured or published cable data')
        samples,reports[key]=affine_samples(doc['values'][key],count)
        new_doc['values'][key]=samples.tolist()
        new_doc['provenance'][key]=dict(status='assumed',source=f'Affine midpoint field reconstructed from {old.cells} fresh assumed cells; not live-state remeshing')
    updated=replace(model,base=replace(model.base,drive=replace(model.base.drive,mechanical=replace(old,cells=count))))
    new_design['person_design']['model']=artifact_json.normalize(asdict(updated.base))
    new_design['person_design']['provenance']['drive']=dict(status='assumed',source=f'Only cable mesh count changed from {old.cells} to {count}; physical model retained')
    new_design['name']+=f' / {count} cells';new_doc['name']+=f' / affine {count} cells'
    rebuilt,_=inputs.parse(artifact_json.dumps(new_design).encode())
    _,construction,_=initial.parse(artifact_json.dumps(new_doc).encode(),rebuilt)
    if rebuilt!=updated:raise ValueError('Exact mesh-only model roundtrip required')
    return new_design,new_doc,dict(old_cells=old.cells,new_cells=count,fields=reports,construction=construction,
        scope='Same assumed affine fresh fields sampled at new cell midpoints. Discrete energy quadrature may differ. No evolved-state conversion or equilibrium solve.')


if __name__=='__main__':
    import hashlib,json
    from scripts.run_selected_regression import sources
    p=argparse.ArgumentParser()
    for key in ('design','input','output'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--cells',type=int,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    before=sources();raw=[f.read_bytes() for f in (a.design,a.input)]
    original,design_doc=inputs.parse(raw[0])
    _,_,initial_doc=initial.parse(raw[1],original)
    design,doc,report=refine(design_doc,initial_doc,a.cells)
    report.update(sources_unchanged=before==sources(),source_manifest=before,
        input_hashes={str(f.resolve()):hashlib.sha256(v).hexdigest() for f,v in zip((a.design,a.input),raw)})
    report['passed']=report['sources_unchanged'] and all(f.read_bytes()==v for f,v in zip((a.design,a.input),raw))
    if not report['passed']:raise RuntimeError('Sources or inputs changed')
    a.output.mkdir(parents=True)
    for name,value in (('design.json',design),('initial.json',doc),('summary.json',report)):
        (a.output/name).write_text(artifact_json.dumps(value),encoding='utf-8')
    print({k:report[k] for k in ('passed','old_cells','new_cells')})

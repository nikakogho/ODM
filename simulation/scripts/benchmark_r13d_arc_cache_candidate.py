"""Isolated pure-basis cache experiment; does not change production functions on disk."""
from dataclasses import replace
from functools import lru_cache
import argparse
import hashlib
import math
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_arc_material as arc,r13_storage_chain as chain
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_storage_chain import fixture
from simulation.scripts.run_regression import manifest

original_basis=arc.basis; original_derivative=arc.derivative_basis; original_integral=arc.elastic_integral

@lru_cache(maxsize=1024,typed=True)
def cached_basis(n,u):
    result=original_basis(n,u); result.flags.writeable=False; return result

@lru_cache(maxsize=1024,typed=True)
def cached_derivative(n,u):
    result=original_derivative(n,u); result.flags.writeable=False; return result

@lru_cache(maxsize=33)
def powers(degree):
    return tuple((np.polynomial.Polynomial((0.,1.))**k,np.polynomial.Polynomial((1.,-1.))**(degree-k)) for k in range(degree+1))

def candidate_integral(controls,arc_length,ea,nodes,weights):
    degree=len(controls)-1; poly=np.polynomial.Polynomial((0.,))
    for k,value in enumerate(np.real(controls)):
        left,right=powers(degree)[k]; poly+=value*math.comb(degree,k)*left*right
    threshold=poly.deriv()-arc_length; coefficients=threshold.coef
    scale=max(1.,float(np.max(abs(coefficients))))
    while len(coefficients)>1 and abs(coefficients[-1])<1e-14*scale: coefficients=coefficients[:-1]
    roots=np.polynomial.polynomial.polyroots(coefficients) if len(coefficients)>1 else ()
    points=sorted(set((0.,1.,*(float(z.real) for z in roots if abs(z.imag)<1e-8 and 0<z.real<1))))
    result=0.
    for a,b in zip(points,points[1:]):
        if np.polynomial.polynomial.polyval((a+b)/2,coefficients)>=0: continue
        for u,w in zip(nodes,weights): result+=(b-a)*w*arc.raw_evaluate(controls,a+(b-a)*u,arc_length,ea)['elastic_density_du']
    return result

def select(enabled):
    arc.basis=(lambda n,u:cached_basis(n,u).copy()) if enabled else original_basis
    arc.derivative_basis=(lambda n,u:cached_derivative(n,u).copy()) if enabled else original_derivative
    arc.elastic_integral=candidate_integral if enabled else original_integral

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args()
    if args.output.exists(): raise SystemExit('Refusing to overwrite cache experiment')
    args.output.mkdir(parents=True); before=manifest(); rng=np.random.default_rng(13305); nodes,weights=chain.spatial.quadrature(8)
    exact=True
    for degree in (1,2,4,8):
        for _ in range(25):
            controls=np.cumsum(rng.uniform(.01,.1,degree+1)).astype(complex); controls[rng.integers(degree+1)]+=1j*1e-25
            length=float(rng.uniform(.2,.8)); select(False); a=arc.elastic_integral(controls,length,100.,nodes,weights)
            select(True); b=arc.elastic_integral(controls,length,100.,nodes,weights); exact=exact and a==b
    rows=[]
    for cells in (1,2,4,8):
        model,state=fixture(); model,state=chain.refine_spans(model,state,cells) if cells>1 else (model,state)
        model=replace(model,numerical_backend='compiled'); timings={False:[],True:[]}; differences=[]
        for _ in range(4):
            outputs={}
            for enabled in (False,True):
                select(enabled); begin=time.perf_counter(); result=chain.evaluate(model,state)
                timings[enabled].append(time.perf_counter()-begin); outputs[enabled]=result['acceleration']
            differences.append(float(np.max(abs(outputs[False]-outputs[True]))))
        row={'cells':cells,'baseline_median_s':float(np.median(timings[False][1:])),'cached_median_s':float(np.median(timings[True][1:])),
             'maximum_acceleration_difference':max(differences),'raw_timings':{'original':timings[False],'candidate':timings[True]}}
        row['speedup']=row['baseline_median_s']/row['cached_median_s']; rows.append(row)
    select(False)
    report={'exact_random_complex_integrals':exact,'rows':rows,'inputs_unchanged':before==manifest(),
            'source_manifest':before,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Process-local candidate benchmark with concurrent regression load; no production enablement, restart or event qualification.'}
    (args.output/'summary.json').write_text(dumps(report),encoding='utf-8'); print(dumps({k:report[k] for k in ('exact_random_complex_integrals','rows','inputs_unchanged')}))

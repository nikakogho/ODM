"""Positive-weight quadrature with a shared absolute error budget.

Integrates each accepted dense-output interval separately, then refines the
largest estimated error. It does not demand the same error per unit time in
every tiny leaf. Estimates remain quadrature diagnostics, not rigorous bounds.
"""
import heapq
import numpy as np
from scripts.passive_rate_quadrature import RULES


def integrate_segments(rate,breakpoints,positive_indices,atol=1e-11,rtol=1e-9,max_refinements=4096):
    points=np.asarray(breakpoints,dtype=float)
    if points.ndim!=1 or len(points)<2 or not np.all(np.isfinite(points)) or np.any(np.diff(points)<=0):raise ValueError('Finite strictly increasing interval boundaries')
    if not np.isfinite(atol+rtol) or atol<=0 or rtol<0 or type(max_refinements) is not int or max_refinements<0:raise ValueError('Finite quadrature settings')
    evaluations=0;serial=0;heap=[]
    def rule(a,b,order):
        nonlocal evaluations
        # Endpoint-aware Simpson comparison prevents a near-edge corner from
        # being invisible to two interior-only Gauss rules on the same leaf.
        nodes,weights=(np.array([-1.,0.,1.]),np.array([1.,4.,1.])/3) if order==3 else RULES[order]
        values=[]
        for x in nodes:
            value=np.asarray(rate(a+(b-a)*(x+1)/2),dtype=float);evaluations+=1
            if value.ndim!=1 or not np.all(np.isfinite(value)) or any(value[i]<0 for i in positive_indices):raise ValueError('Finite rates with nonnegative passive components')
            values.append(value)
        return (b-a)/2*(weights@np.asarray(values))
    def leaf(a,b):
        nonlocal serial
        coarse=rule(a,b,3);fine=rule(a,b,5);error=abs(fine-coarse);serial+=1
        node=(a,b,fine,error);heapq.heappush(heap,(-float(max(error)),serial,node));return fine,error
    values=[];errors=[]
    for a,b in zip(points[:-1],points[1:]):
        value,error=leaf(float(a),float(b));values.append(value);errors.append(error)
    total=np.sum(values,axis=0);error=np.sum(errors,axis=0);refinements=0
    while np.any(error>atol+rtol*abs(total)):
        if refinements>=max_refinements:raise RuntimeError('Global ledger quadrature refinement budget exceeded')
        _,_,(a,b,value,old_error)=heapq.heappop(heap);mid=a+(b-a)/2
        if mid==a or mid==b:raise RuntimeError('Ledger interval below floating-point time resolution')
        left,el=leaf(a,mid);right,er=leaf(mid,b)
        total+=left+right-value;error=np.maximum(0.,error+el+er-old_error);refinements+=1
    return total,dict(estimated_error_J=error.tolist(),absolute_budget_J=atol,relative_budget=rtol,
        evaluations=evaluations,refinements=refinements,leaves=len(heap))

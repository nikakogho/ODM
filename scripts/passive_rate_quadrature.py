"""Positive-weight adaptive ledger quadrature with explicit signed components."""
import numpy as np

RULES={n:np.polynomial.legendre.leggauss(n) for n in (3,5)}


def integrate(rate,start,end,positive_indices,atol=1e-12,rtol=1e-9,max_depth=12):
    if not np.isfinite(start+end) or end<=start or not np.isfinite(atol+rtol) or atol<=0 or rtol<0 or type(max_depth) is not int or max_depth<0:raise ValueError('Finite ordered quadrature interval and tolerances')
    def rule(a,b,n):
        nodes,weights=RULES[n];values=[]
        for x in nodes:
            value=np.asarray(rate((a+b)/2+(b-a)*x/2),dtype=float)
            if value.ndim!=1 or not np.all(np.isfinite(value)) or any(value[i]<0 for i in positive_indices):raise ValueError('Finite ledger rates with nonnegative passive components')
            values.append(value)
        return (b-a)/2*(weights@np.asarray(values))
    def visit(a,b,budget,depth):
        coarse=rule(a,b,3);fine=rule(a,b,5)
        if np.all(abs(fine-coarse)<=budget+rtol*abs(fine)):return fine
        if depth==max_depth:raise RuntimeError(f'Ledger quadrature refinement budget: width={b-a:.3g}, max_error={float(max(abs(fine-coarse))):.3g}, absolute_budget={budget:.3g}')
        midpoint=(a+b)/2
        return visit(a,midpoint,budget/2,depth+1)+visit(midpoint,b,budget/2,depth+1)
    return visit(start,end,atol,0)

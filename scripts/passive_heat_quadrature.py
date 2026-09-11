"""Positive adaptive 3/6-point quadrature with a bounded error-estimator budget."""
from functools import lru_cache
import heapq
import numpy as np


class UnresolvedHeat(RuntimeError):pass


@lru_cache(maxsize=2)
def rule(order):return np.polynomial.legendre.leggauss(order)


def integrate(rate,times,tolerance,maximum_depth=20):
    times=np.asarray(times,dtype=float)
    if times.ndim!=1 or len(times)<2 or not np.all(np.isfinite(times)) or np.any(np.diff(times)<=0) or type(tolerance) not in (int,float) or not np.isfinite(tolerance) or tolerance<=0:raise ValueError('Finite ordered intervals and positive tolerance')
    if type(maximum_depth) is not int or maximum_depth<0:raise ValueError('Nonnegative refinement budget')
    shape=None;calls=0;deepest=0;cache={}
    def sample(time):
        nonlocal shape,calls
        if time in cache:return cache[time]
        value=np.asarray(rate(time),dtype=float);calls+=1
        if value.ndim!=1 or value.size==0 or not np.all(np.isfinite(value)) or np.min(value)<0:raise ValueError('Finite nonnegative heat-rate vector required')
        if shape is None:shape=value.shape
        if value.shape!=shape:raise ValueError('Stable heat dimensions')
        cache[time]=value;return value
    def quadrature(left,right,order):
        total=None;nodes,weights=rule(order)
        for node,weight in zip(nodes,weights):
            value=sample((left+right)/2+node*(right-left)/2)
            if total is None:total=np.zeros(shape)
            total+=weight*(right-left)/2*value
        return total
    def interval(left,right,depth):
        nonlocal deepest
        deepest=max(deepest,depth);low=quadrature(left,right,3);high=quadrature(left,right,6)
        simpson=(right-left)/6*(sample(left)+4*sample((left+right)/2)+sample(right))
        error=float(max(np.max(abs(low-high)),np.max(abs(simpson-high))))
        return (left,right,high,error,depth)
    active={};queue=[];serial=0
    for left,right in zip(times[:-1],times[1:]):
        row=interval(left,right,0);active[serial]=row;heapq.heappush(queue,(-row[3],serial));serial+=1
    while sum(row[3] for row in active.values())>tolerance:
        _,index=heapq.heappop(queue);left,right,_,_,depth=active.pop(index);mid=(left+right)/2
        if depth>=maximum_depth or mid in (left,right):raise UnresolvedHeat('Physical heat quadrature refinement exhausted')
        for a,b in ((left,mid),(mid,right)):
            row=interval(a,b,depth+1);active[serial]=row;heapq.heappush(queue,(-row[3],serial));serial+=1
    total=sum((row[2] for row in active.values()),np.zeros(shape));error=sum(row[3] for row in active.values())
    return total,dict(error_estimate=error,evaluations=calls,maximum_depth=deepest)

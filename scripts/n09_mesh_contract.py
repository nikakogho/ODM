"""Affine reference-coordinate partitions for a moving cable.

zeta_i(L)=a_i+b_i L measured from the outlet. Material velocity adds
(1-b(s))*Ldot*x_zeta, not (1-i/N)*Ldot*x_zeta for a nonuniform partition.
This contract alone does not modify or qualify the integrated runtime.
"""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Partition:
    offsets_m: tuple
    length_fractions: tuple
    minimum_length_m: float
    maximum_length_m: float

    def __post_init__(self):
        if not isinstance(self.offsets_m,tuple) or not isinstance(self.length_fractions,tuple) or len(self.offsets_m)!=len(self.length_fractions) or not 2<=len(self.offsets_m)<=257:raise ValueError('Matched bounded partition arrays')
        values=np.r_[self.offsets_m,self.length_fractions,self.minimum_length_m,self.maximum_length_m]
        if not np.all(np.isfinite(values)) or not 0<self.minimum_length_m<self.maximum_length_m:raise ValueError('Finite positive length domain')
        if self.offsets_m[0]!=0 or self.offsets_m[-1]!=0 or self.length_fractions[0]!=0 or self.length_fractions[-1]!=1:raise ValueError('Exact physical material endpoints')
        if min(self.length_fractions)<0 or max(self.length_fractions)>1:raise ValueError('Partition rates must lie within material endpoints')
        # Affine h(L): positivity at both domain endpoints proves it throughout.
        for length in (self.minimum_length_m,self.maximum_length_m):
            if min(np.diff(np.array(self.offsets_m)+length*np.array(self.length_fractions)))<=1e-9:raise ValueError('Partition folds or collapses inside declared length range')

    @property
    def cells(self):return len(self.offsets_m)-1

    def knots(self,length):
        if not np.isfinite(length) or not self.minimum_length_m<=length<=self.maximum_length_m:raise ValueError('Length outside declared partition domain')
        return np.array(self.offsets_m)+length*np.array(self.length_fractions)

    def element(self,length,i,z):
        if type(i) is not int or not 0<=i<self.cells or not 0<=z<=1:raise ValueError('Element sample inside partition')
        knots=self.knots(length);b=np.array(self.length_fractions)
        return dict(reference_length_m=float(knots[i+1]-knots[i]),reference_position_m=float((1-z)*knots[i]+z*knots[i+1]),
            transport_coefficient=float(1-(1-z)*b[i]-z*b[i+1]),length_derivative=float(b[i+1]-b[i]))


def uniform(cells,minimum=.1,maximum=20.):
    if type(cells) is not int or not 1<=cells<=256:raise ValueError('Bounded integer cell count')
    return Partition((0.,)*(cells+1),tuple(np.linspace(0.,1.,cells+1)),minimum,maximum)


def outlet_refined(local_cells=16,free_cells=16,local_length=.1,minimum=.21,maximum=19.99):
    if type(local_cells) is not int or type(free_cells) is not int or min(local_cells,free_cells)<1 or local_cells+free_cells>256 or not np.isfinite(local_length) or local_length<=0:raise ValueError('Bounded local/free mesh allocation')
    s=np.arange(1,free_cells+1)/free_cells
    offsets=np.r_[np.linspace(0.,local_length,local_cells+1),local_length*(1-s)]
    slopes=np.r_[np.zeros(local_cells+1),s]
    return Partition(tuple(offsets),tuple(slopes),minimum,maximum)

"""Installed BDF with deterministic initial high-order scratch storage.

No method coefficients, tolerances or physical equations change. The first
unused high-order difference otherwise reads np.empty storage and can emit
an invalid-subtraction warning for signalling NaN bit patterns.
"""
from scipy.integrate import BDF
from scipy.integrate._ivp.bdf import MAX_ORDER


class InitializedBDF(BDF):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        if self.D.shape!=(MAX_ORDER+3,self.n) or self.order!=1:raise RuntimeError('BDF initialization layout changed; review required')
        self.D[2:]=0.

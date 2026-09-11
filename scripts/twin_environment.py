"""Two line-local environments and once-only common body force ports.

No inter-line contact or articulated person is implied by this assembly.
"""
from dataclasses import dataclass
import numpy as np
from scripts import twin_winding as twin
from experiments import variational_environment as env


@dataclass(frozen=True)
class Environment:
    mechanical: twin.Model
    lines: tuple
    common_springs: tuple = ()

    def __post_init__(self):
        if not isinstance(self.mechanical,twin.Model):raise ValueError('Explicit twin mechanical model')
        if not isinstance(self.lines,tuple) or len(self.lines)!=2:raise ValueError('Two explicit line environments')
        for i,line in enumerate(self.lines):
            if not isinstance(line,env.Environment) or line.mechanical!=self.mechanical.component(i):raise ValueError('Line environment model mismatch')
            if any('hook' not in (s.a.body,s.b.body) for s in line.springs):raise ValueError('Common body spring belongs in once-only common collection')
        if not isinstance(self.common_springs,tuple) or not all(isinstance(s,env.Spring) for s in self.common_springs):raise ValueError('Explicit common springs')
        if any(p.body in ('hook','lower') for s in self.common_springs for p in (s.a,s.b)):raise ValueError('Common spring cannot identify a line hook or absent lower body')

    def evaluate(self,q,v):
        q=np.asarray(q);v=np.asarray(v)
        if q.shape!=(self.mechanical.size,) or v.shape!=q.shape or not np.all(np.isfinite((*q,*v))):raise ValueError('Complete finite twin environment state')
        force=np.zeros(self.mechanical.size);heat=0.;potential=0.
        for i,line in enumerate(self.lines):
            index=self.mechanical.indices(i);f,h,u=line.evaluate(q[index],v[index]);force[index]+=f;heat+=h;potential+=u
        index=self.mechanical.indices(0)
        for spring in self.common_springs:
            f,h,u=spring.evaluate(self.mechanical.component(0),q[index],v[index]);force[index]+=f;heat+=h;potential+=u
        return force,float(heat),float(potential)

    def potential(self,q):return self.evaluate(q,np.zeros(self.mechanical.size))[2]

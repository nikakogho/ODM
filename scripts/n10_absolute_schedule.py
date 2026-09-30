"""Service timing on a real absolute epoch; relative phases retain their grid."""
from dataclasses import dataclass,fields
from functools import cached_property
import math
from types import SimpleNamespace
from scripts.n10_service_schedule import Schedule as GridSchedule


@dataclass(frozen=True)
class Schedule(GridSchedule):
    def __post_init__(self):
        if type(self.start_s) not in (int,float) or not math.isfinite(self.start_s) or self.start_s<0:
            raise ValueError('Finite nonnegative absolute epoch required')
        # Reuse all existing relative-duration validation without rounding time.
        GridSchedule(**{f.name:0. if f.name=='start_s' else getattr(self,f.name) for f in fields(self)})

    @cached_property
    def relative(self):
        return GridSchedule(**{f.name:0. if f.name=='start_s' else getattr(self,f.name) for f in fields(self)})

    def force(self,s,**kw):
        phase=s.time-self.start_s
        # Only command evaluation: preserve the physical state and absolute clock.
        # A translated exact phase may differ by a handful of float ulps.
        uncertainty=8*math.ulp(max(1.,abs(s.time),abs(self.start_s)))
        for boundary in (self.relative.release,self.relative.unload_start,self.relative.isolation_request):
            if abs(phase-boundary)<=uncertainty:
                phase=boundary;break
        return self.relative.force(SimpleNamespace(time=phase,q=s.q,v=s.v),**kw)

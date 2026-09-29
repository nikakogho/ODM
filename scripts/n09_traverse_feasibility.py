"""Conditional screw-speed/buckling screen, not a complete assembly rating.

Primary formula source: Thomson Ball Screws and Ball Splines, metric
engineering guidelines (printed p153). Root diameter must be supplied; nominal
diameter is NOT substituted. A nut's own speed/load limits are separate inputs.
"""
from dataclasses import dataclass
import math

FIXITY={'fixed-free':(.36,.25),'supported-supported':(1.,1.),'fixed-supported':(1.47,2.),'fixed-fixed':(2.23,4.)}

@dataclass(frozen=True)
class Screw:
    nominal_diameter_m:float=.016
    root_diameter_m:float=.01288
    support_span_m:float=.52
    screw_lead_m:float=.005
    drum_to_screw_ratio:float=1.1
    material_radius_m:float=.04550841945674773
    fixity:str='fixed-supported'
    nut_maximum_rpm:float|None=None
    nut_static_load_N:float=13100.
    derating:float=.8

    def __post_init__(self):
        if self.fixity not in FIXITY:raise ValueError('Declared end fixity required')
        for k,v in vars(self).items():
            if k=='fixity' or (k=='nut_maximum_rpm' and v is None):continue
            if type(v) not in (int,float) or not math.isfinite(v) or v<=0:raise ValueError('Positive finite physical inputs')
        if self.root_diameter_m>=self.nominal_diameter_m or self.derating>.8:raise ValueError('Root geometry and at most 80 percent screening limit required')


def assess(screw,material_speed_m_s,axial_compression_N):
    if any(type(x) not in (float,int) or not math.isfinite(x) or x<0 for x in (material_speed_m_s,axial_compression_N)):raise ValueError('Finite nonnegative speed and compression magnitudes required')
    s=screw;speed_factor,buckling_factor=FIXITY[s.fixity];d=s.root_diameter_m*1000.;L=s.support_span_m*1000.
    rpm=60*s.drum_to_screw_ratio*material_speed_m_s/(2*math.pi*s.material_radius_m)
    critical=speed_factor*1.2e8*d/L**2;allowed=s.derating*critical
    buckle=buckling_factor*9.687e4*d**4/L**2;load_allowed=min(s.derating*buckle,s.nut_static_load_N)
    return dict(required_screw_rpm=rpm,carriage_speed_m_s=rpm*s.screw_lead_m/60,
        critical_screw_rpm=critical,screened_screw_rpm=allowed,screw_speed_passed=rpm<=allowed,
        screened_compression_N=load_allowed,compression_passed=axial_compression_N<=load_allowed,
        nut_speed_passed=None if s.nut_maximum_rpm is None else rpm<=s.nut_maximum_rpm,
        hardware_qualified=False,remaining=['Exact ordered screw/nut revision','Actual bearing fixity and machining','Nut recirculation speed','Bearing and rail load/moment capacity','Belt and pulley duty','Fatigue, lubrication, contamination, cost and physical validation'])

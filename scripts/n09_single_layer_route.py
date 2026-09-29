"""Single-layer helical winding + mechanically phased moving point guide.

Exact geometric inventory and static virtual work for the declared reduction.
Point redirects omit finite wrap arcs, contact, compliance, inertia and losses;
this is a topology candidate, NOT the integrated physical dynamics runtime.
The single layer deliberately has no mid-duty end reversal/layer crossover.
"""
from dataclasses import dataclass
import math
import numpy as np
from scripts.n09_spool_route import tangent,reaction


@dataclass(frozen=True)
class Route:
    barrel_inner: float=.04
    barrel_wall: float=.003
    rope_diameter: float=.005
    width: float=.40
    pitch: float=.0055
    total_rope: float=20.
    guide_radial: float=.15
    outlet_axial: float=.08
    outlet_radial: float=.40
    reserve_turns: float=4.

    def __post_init__(self):
        if any(not math.isfinite(v) for v in vars(self).values()):raise ValueError('Finite route inputs required')
        if min(self.barrel_inner,self.barrel_wall,self.rope_diameter,self.width,self.pitch,self.total_rope,self.reserve_turns)<=0:raise ValueError('Positive geometric inputs required')
        if self.pitch<self.rope_diameter or self.width<self.pitch or self.guide_radial<=self.radius or self.outlet_radial<=self.guide_radial:raise ValueError('Separated non-overlapping helix and radial guide inputs required')
        if self.capacity<=self.reserve:raise ValueError('Useful rope outside reserve required')

    @property
    def radius(self):return self.barrel_inner+self.barrel_wall+self.rope_diameter/2
    @property
    def k(self):return self.pitch/(2*math.pi)
    @property
    def helix_radius(self):return math.hypot(self.radius,self.k)
    @property
    def start_axial(self):return -(self.width-self.rope_diameter)/2
    @property
    def turns(self):return math.floor((self.width-self.rope_diameter)/self.pitch)
    @property
    def capacity(self):return self.turns*2*math.pi*self.helix_radius
    @property
    def reserve(self):return self.reserve_turns*2*math.pi*self.helix_radius
    @property
    def incoming_perpendicular(self):return math.sqrt(self.guide_radial**2-self.radius**2)
    @property
    def tracking_offset(self):return self.incoming_perpendicular*self.k/self.radius
    @property
    def incoming_length(self):return math.hypot(self.incoming_perpendicular,self.tracking_offset)

    def from_wound(self,S,tension=1.):
        if not math.isfinite(S) or not self.reserve<=S<=min(self.capacity,self.total_rope):raise ValueError('Wound material outside single-layer/reserve bounds')
        if not math.isfinite(tension) or tension<0:raise ValueError('Nonnegative tension required')
        angle=S/self.helix_radius;x=self.start_axial+self.k*angle
        guide=np.array([0.,x+self.tracking_offset,self.guide_radial]);outlet=np.array([0.,self.outlet_axial,self.outlet_radial])
        t=tangent([0,0,0],[0,1,0],self.radius,x,guide);span=outlet-guide;length=np.linalg.norm(span);outgoing=span/length
        L=self.total_rope-S-t.span-length
        if L<=0:raise ValueError('No positive external free length')
        effective=self.helix_radius-self.k*outgoing[1]
        F=reaction(t,tension,outgoing)
        bare=tension*abs(t.torque_per_tension);cam=-F[1]*self.k
        return dict(wound_m=S,external_m=float(L),internal_m=float(t.span+length),winding_angle_rad=angle,
            pickup_m=t.pickup,guide_m=guide.tolist(),outlet_m=outlet.tolist(),guide_force_N=F.tolist(),
            winding_radius_m=self.radius,effective_radius_m=float(effective),bare_drum_torque_Nm=bare,
            carriage_drive_torque_Nm=float(cam),total_drive_torque_Nm=float(bare+cam),
            guide_axial_per_external_length=-self.k/effective,
            incoming_helix_angle_rad=math.atan2(self.k,self.radius))

    def at_external(self,L,tension=1.):
        if not math.isfinite(L) or L<=0:raise ValueError('Positive external length required')
        b=self.total_rope-L-self.incoming_length;a=self.k/self.helix_radius
        A=self.outlet_axial-self.start_axial-self.tracking_offset;D=self.outlet_radial-self.guide_radial
        S=(b-A*a-math.sqrt((a*b-A)**2+(1-a*a)*D*D))/(1-a*a)
        result=self.from_wound(S,tension)
        if abs(result['external_m']-L)>1e-10:raise ValueError('Inventory inversion branch mismatch')
        return result

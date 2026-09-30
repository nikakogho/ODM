"""Custom coupling geometry/necessary stress bounds, not a manufactured rating.

Two turned annular blanks; one carries rectangular male dogs, one has mating
pockets. Beam/contact proxies omit fillets, hub/key, rim stresses, fatigue,
impact, bearing support, tolerances and actuator/latch realization. A separately
accounted limiter remains mandatory; a positive coupling is not a slip clutch.
"""
import argparse,hashlib,math
from dataclasses import dataclass,asdict
from pathlib import Path
import numpy as np
from scripts import artifact_json


@dataclass(frozen=True)
class Geometry:
    outer_radius_m:float=.045
    bore_radius_m:float=.0175
    ring_thickness_m:float=.012
    dog_radius_m:float=.035
    dog_width_m:float=.014
    dog_depth_m:float=.014
    dog_length_m:float=.006
    pocket_clearance_m:float=.0001
    dogs:int=6
    density_kg_m3:float=7850.
    actuator_latch_allowance_kg:float=.4

    def __post_init__(self):
        if type(self.dogs) is not int or self.dogs<2:raise ValueError('At least two explicitly counted dogs required')
        if any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in asdict(self).values()):raise ValueError('Positive finite geometry inputs required')
        w=self.dog_width_m+self.pocket_clearance_m;d=self.dog_depth_m+self.pocket_clearance_m
        if self.dog_length_m>=self.ring_thickness_m or self.dog_radius_m-d/2<=self.bore_radius_m or math.hypot(self.dog_radius_m+d/2,w/2)>=self.outer_radius_m:raise ValueError('Pocket must remain inside the annular blank with backing material')
        if 2*self.dog_radius_m*math.sin(math.pi/self.dogs)<=math.hypot(w,d):raise ValueError('Conservative separated pocket envelopes required')


def phase_fits(g,angle):
    if not math.isfinite(angle):raise ValueError('Finite relative phase required')
    pitch=2*math.pi/g.dogs;delta=(angle+pitch/2)%pitch-pitch/2;c,s=math.cos(delta),math.sin(delta)
    corners=np.array([[g.dog_radius_m+x*g.dog_depth_m/2,y*g.dog_width_m/2] for x in (-1,1) for y in (-1,1)])
    moved=corners@np.array([[c,s],[-s,c]])-np.array([g.dog_radius_m,0.])
    return bool(np.all(abs(moved[:,0])<=(g.dog_depth_m+g.pocket_clearance_m)/2) and np.all(abs(moved[:,1])<=(g.dog_width_m+g.pocket_clearance_m)/2))


def assess(g,torque_Nm=160.,load_sharing=1,notch_factor=3.,yield_strength_Pa=250e6):
    if type(load_sharing) is not int or not 1<=load_sharing<=g.dogs or any(not math.isfinite(v) or v<=0 for v in (torque_Nm,notch_factor,yield_strength_Pa)) or notch_factor<1:raise ValueError('Declared positive load/material hypotheses required')
    base_mass=math.pi*(g.outer_radius_m**2-g.bore_radius_m**2)*g.ring_thickness_m*g.density_kg_m3
    dog_mass=g.dog_width_m*g.dog_depth_m*g.dog_length_m*g.density_kg_m3
    pw=g.dog_width_m+g.pocket_clearance_m;pd=g.dog_depth_m+g.pocket_clearance_m
    pocket_mass=pw*pd*g.dog_length_m*g.density_kg_m3
    base_J=.5*base_mass*(g.outer_radius_m**2+g.bore_radius_m**2)
    dog_J=dog_mass*(g.dog_radius_m**2+(g.dog_width_m**2+g.dog_depth_m**2)/12)
    pocket_J=pocket_mass*(g.dog_radius_m**2+(pw**2+pd**2)/12)
    force=torque_Nm/(g.dog_radius_m*load_sharing)
    bending=force*(g.dog_length_m/2)/(g.dog_depth_m*g.dog_width_m**2/6)
    shear=1.5*force/(g.dog_width_m*g.dog_depth_m)
    equivalent=math.sqrt((notch_factor*bending)**2+3*(notch_factor*shear)**2)
    lo,hi=0.,math.pi/g.dogs
    for _ in range(60):
        mid=(lo+hi)/2
        if phase_fits(g,mid):lo=mid
        else:hi=mid
    return dict(geometry=asdict(g),torque_Nm=torque_Nm,load_sharing=load_sharing,notch_factor=notch_factor,yield_strength_Pa=yield_strength_Pa,
        male_mass_kg=base_mass+g.dogs*dog_mass,female_mass_kg=base_mass-g.dogs*pocket_mass,
        modeled_coupling_and_actuator_allowance_kg=2*base_mass+g.dogs*(dog_mass-pocket_mass)+g.actuator_latch_allowance_kg,
        male_J_kg_m2=base_J+g.dogs*dog_J,female_J_kg_m2=base_J-g.dogs*pocket_J,
        nominal_contact_Pa=force/(g.dog_depth_m*g.dog_length_m),nominal_bending_Pa=bending,
        assumed_notch_equivalent_Pa=equivalent,necessary_yield_ratio=yield_strength_Pa/equivalent,
        passes_declared_2x_yield_proxy=yield_strength_Pa/equivalent>=2.,phase_half_window_rad=lo,
        hardware_qualified=False,complete_mass=False,price_quoted=False)


def run(output):
    if output.exists():raise ValueError('Fresh screen required')
    g=Geometry();rows=[assess(g,torque_Nm=t,load_sharing=n,notch_factor=k,yield_strength_Pa=y) for t in (120.,160.) for n in (1,3) for k in (1.5,3.) for y in (250e6,500e6)]
    result=dict(scope=__doc__,rows=rows,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        status='Necessary geometry and stress proxies only; material strengths and notch factors are hypotheses, not named alloy ratings.',
        missing=['Actuator/latch geometry and finite force/work','Loaded release and engagement phase/delay','Hub/key and ring/pocket-root strength','Fatigue, impact and contamination','Bearings, shaft and retention','Housing/package clearance and whole-launch recheck','Supplier/manufacturing cost and measured material/assembly properties'])
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:v for k,v in rows[7].items() if k!='geometry'},flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)

"""Physical-rotor topology screen; no flight or switching trajectory claim."""
from dataclasses import dataclass
import math


def finite(x,name,minimum=0.):
    if type(x) not in (int,float) or not math.isfinite(x) or x<minimum:
        raise ValueError(name+': finite value above lower bound required')
    return float(x)


@dataclass(frozen=True)
class Rotor:
    name: str
    inertia_kg_m2: float
    maximum_rpm: float
    brake_capacity_nm: float = 0.
    released_drag_nm: float = 0.

    def __post_init__(self):
        if not isinstance(self.name,str) or not self.name.strip(): raise ValueError('Rotor identity required')
        for name in ('inertia_kg_m2','maximum_rpm','brake_capacity_nm','released_drag_nm'):
            finite(getattr(self,name),name)
        if self.inertia_kg_m2<=0 or self.maximum_rpm<=0: raise ValueError('Positive inertia and speed limit required')


@dataclass(frozen=True)
class Link:
    name: str
    first: str
    second: str
    speed_second_over_first: float
    closed: bool = True

    def __post_init__(self):
        for value in (self.name,self.first,self.second):
            if not isinstance(value,str) or not value.strip(): raise ValueError('Link identity and endpoints required')
        r=self.speed_second_over_first
        if type(r) not in (int,float) or not math.isfinite(r) or r==0: raise ValueError('Nonzero finite speed ratio required')
        if type(self.closed) is not bool or self.first==self.second: raise ValueError('Invalid topology switch or self link')


def referred(rotors,links,output):
    """Refer each connected physical inertia once; reject ambiguous loops.

    Gear ratios impose kinematic constraints. This screen assumes ideal
    transmission when computing brake capacity; it is an upper bound, not
    a friction/backdrive or strength qualification.
    """
    rotors=tuple(rotors); links=tuple(links)
    if not rotors or any(not isinstance(r,Rotor) for r in rotors): raise ValueError('Physical rotors required')
    lookup={r.name:r for r in rotors}
    if len(lookup)!=len(rotors) or output not in lookup: raise ValueError('Duplicate rotor or missing output')
    if any(not isinstance(l,Link) for l in links): raise ValueError('Typed links required')
    if len({l.name for l in links})!=len(links): raise ValueError('Duplicate link identity')
    graph={k:[] for k in lookup}; all_graph={k:[] for k in lookup}
    for l in links:
        if l.first not in lookup or l.second not in lookup: raise ValueError('Unknown link endpoint')
        all_graph[l.first].append(l.second); all_graph[l.second].append(l.first)
        if l.closed:
            graph[l.first].append((l.second,l.speed_second_over_first))
            graph[l.second].append((l.first,1/l.speed_second_over_first))
    # Cyclic transmission closure/parallel load paths need a different model,
    # even when one switch happens to open the cycle in this case.
    visited=set()
    def visit(node,parent):
        if node in visited: raise ValueError('Cyclic/parallel topology unsupported')
        visited.add(node)
        for neighbour in all_graph[node]:
            if neighbour!=parent: visit(neighbour,node)
    # Detect parallel edges explicitly (parent skipping alone misses these).
    pairs=[frozenset((l.first,l.second)) for l in links]
    if len(set(pairs))!=len(pairs): raise ValueError('Parallel topology unsupported')
    for node in lookup:
        if node not in visited: visit(node,None)
    ratios={output:1.}; pending=[output]
    while pending:
        node=pending.pop()
        for neighbour,ratio in graph[node]:
            if neighbour not in ratios:
                ratios[neighbour]=ratios[node]*ratio; pending.append(neighbour)
    terms={name:lookup[name].inertia_kg_m2*ratio**2 for name,ratio in ratios.items()}
    inertia=sum(terms.values())
    if not math.isfinite(inertia): raise ValueError('Referred inertia overflow')
    return dict(ratios=ratios,inertia_terms_kg_m2=terms,output_inertia_kg_m2=inertia,
                disconnected_rotors=sorted(set(lookup)-set(ratios)),
                ideal_brake_capacity_nm=sum(lookup[n].brake_capacity_nm*abs(k) for n,k in ratios.items()),
                released_drag_nm=sum(lookup[n].released_drag_nm*abs(k) for n,k in ratios.items()))


def launch_screen(rotors,links,output,*,radius_m,projectile_mass_kg,launcher_work_j,
                  desired_line_speed_m_s,travel_m,guide_drag_n=0.,tail_tension_n=0.):
    rotors=tuple(rotors); links=tuple(links)
    for name,value in locals().copy().items():
        if name in ('radius_m','projectile_mass_kg','launcher_work_j','desired_line_speed_m_s','travel_m','guide_drag_n','tail_tension_n'):
            finite(value,name)
    if radius_m<=0 or projectile_mass_kg<=0: raise ValueError('Positive radius and projectile mass required')
    a=referred(rotors,links,output)
    equivalent=a['output_inertia_kg_m2']/radius_m**2
    loss=(guide_drag_n+tail_tension_n+a['released_drag_nm']/radius_m)*travel_m
    total_mass=projectile_mass_kg+equivalent
    required=.5*total_mass*desired_line_speed_m_s**2+loss
    speeds={n:abs(k)*desired_line_speed_m_s/radius_m*60/(2*math.pi) for n,k in a['ratios'].items()}
    lookup={r.name:r for r in rotors}
    return dict(**a,equivalent_translating_mass_kg=equivalent,
                required_energy_lower_bound_j=required,assumed_drag_work_j=loss,
                ideal_speed_upper_bound_m_s=math.sqrt(2*max(0.,launcher_work_j-loss)/total_mass),
                energy_screen_passed=launcher_work_j>=required,
                requested_rotor_rpm=speeds,speed_screen_passed=all(v<=lookup[n].maximum_rpm for n,v in speeds.items()),
                omissions=['moving rope kinetic energy','gravity','recoil','aerodynamic drag','transient slip','storage entanglement'],
                physical_feasibility_established=False)


def holding_screen(rotors,links,output,*,radius_m,line_tension_n,tail_tension_n=0.):
    for name,v in (('radius',radius_m),('line tension',line_tension_n),('tail tension',tail_tension_n)): finite(v,name)
    if radius_m<=0: raise ValueError('Positive radius required')
    a=referred(rotors,links,output)
    required=abs(line_tension_n-tail_tension_n)*radius_m
    return dict(**a,required_torque_nm=required,
                ideal_holding_margin_nm=a['ideal_brake_capacity_nm']-required,
                ideal_holding_possible=a['ideal_brake_capacity_nm']>=required,
                physical_feasibility_established=False)

"""Isolated material-transport substep and moving-cut ports; no timeline enable.

Reference coordinate s measures unstretched cable length. The FV substep only
advects extensive quantities; it is not the elastic-force evolution operator.
"""
from dataclasses import dataclass
from . import stage12a3_endpoint_ports as p

add, sub, scale, dot, norm = (getattr(p.cable, k) for k in ('add','sub','scale','dot','norm'))


def moving_cut(*, normal, label_rate, tangent, boundary_velocity, density, ea):
    """Outward material flux at a cut s=a(t) or b(t); normal is -1 or +1.

    tangent = dx/ds (includes stretch), v_material = v_cut - tangent*s_dot.
    Traction power uses material velocity, not moving-cut velocity.
    Gravity potential and viscous stress are deliberately absent in this port.
    """
    if type(normal) is not int or normal not in (-1,1): raise p.EnergyError('normal must be -1 or +1')
    rate=p.finite(label_rate,'label rate'); tangent=p.vector(tangent,'tangent')
    vb=p.vector(boundary_velocity,'boundary velocity')
    rho=p.finite(density,'density',positive=True); ea=p.finite(ea,'EA',positive=True)
    stretch=norm(tangent)
    if stretch<=1e-12: raise p.EnergyError('collapsed cut has undefined direction')
    strain=max(stretch-1,0.); tension=ea*strain; psi=.5*ea*strain**2
    v=sub(vb,scale(tangent,rate)); q=-normal*rate
    force=scale(tangent,normal*tension/stretch)
    material_power=dot(force,v); cut_power=dot(force,vb)
    flux=q*(.5*rho*dot(v,v)+psi)
    return {'material_velocity':v,'outward_mass_rate':rho*q,
            'outward_momentum_rate':scale(v,rho*q),'outward_energy_rate':flux,
            'traction_force':force,'traction_power':material_power,
            'cut_power':cut_power,'traction_transport_correction':material_power-cut_power,
            'net_energy_rate':material_power-flux,'strain_energy_per_reference_m':psi}


@dataclass(frozen=True)
class Cell:
    mass: float
    momentum: tuple
    strain_energy: float
    kinetic_inventory: float

    def __post_init__(self):
        object.__setattr__(self,'mass',p.finite(self.mass,'mass',positive=True))
        object.__setattr__(self,'momentum',p.vector(self.momentum,'momentum'))
        for name in ('strain_energy','kinetic_inventory'):
            object.__setattr__(self,name,p.finite(getattr(self,name),name,nonnegative=True))
        if self.unresolved_kinetic < -1e-12*max(1.,self.kinetic_inventory):
            raise p.EnergyError('kinetic inventory below resolved kinetic energy')

    @property
    def unresolved_kinetic(self): return self.kinetic_inventory-dot(self.momentum,self.momentum)/(2*self.mass)

    @property
    def values(self): return (self.mass,*self.momentum,self.strain_energy,self.kinetic_inventory)

    @classmethod
    def uniform(cls,mass,velocity,strain_energy=0.):
        mass=p.finite(mass,'mass',positive=True); v=p.vector(velocity,'velocity')
        return cls(mass,scale(v,mass),strain_energy,.5*mass*dot(v,v))


def totals(cells):
    return tuple(sum(c.values[k] for c in cells) for k in range(6))


def advect(cells, *, speed, dt, ds, left=None, right=None, periodic=False):
    """First-order upwind remap on uniform reference cells, constant mesh speed.

    Reservoirs describe one full cell, not an infinite stored-energy source.
    Net boundary transfer is returned for the caller's reservoir ledger.
    No force update, strain reconstruction or physical heat generation occurs.
    """
    cells=tuple(cells)
    if len(cells)<2 or any(not isinstance(c,Cell) for c in cells): raise p.EnergyError('at least two cells required')
    speed=p.finite(speed,'speed'); dt=p.finite(dt,'dt',positive=True); ds=p.finite(ds,'ds',positive=True)
    cfl=abs(speed)*dt/ds
    if cfl>1: raise p.EnergyError('transport CFL exceeds one')
    if type(periodic) is not bool: raise p.EnergyError('periodic must be bool')
    if periodic and (left is not None or right is not None): raise p.EnergyError('periodic boundaries cannot have reservoirs')
    if not periodic and speed and not isinstance(left if speed>0 else right,Cell): raise p.EnergyError('inflow reservoir required')
    if not speed: return cells, (0.,)*6
    neighbors=(cells[-1],*cells[:-1]) if speed>0 else (*cells[1:],cells[0])
    if not periodic:
        neighbors=(left,*neighbors[1:]) if speed>0 else (*neighbors[:-1],right)
    result=[]
    for old,upstream in zip(cells,neighbors):
        values=tuple((1-cfl)*a+cfl*b for a,b in zip(old.values,upstream.values))
        result.append(Cell(values[0],values[1:4],values[4],values[5]))
    if periodic: transfer=(0.,)*6
    else:
        incoming=left if speed>0 else right; outgoing=cells[-1] if speed>0 else cells[0]
        transfer=tuple(cfl*(a-b) for a,b in zip(incoming.values,outgoing.values))
    return tuple(result),transfer


def steady_guide(*, reference_speed, inlet_tangent, outlet_tangent, density, ea):
    """Steady stationary guide control volume, not a friction/drive solver.

    Signed speed along increasing s; directions are oriented along that same
    coordinate even on reversal. No cable inventory accumulation, heat or
    gravity in this benchmark. Required contact wrench/power are outputs,
    not assertions that a chosen capstan can supply them.
    """
    q=p.finite(reference_speed,'reference speed')
    cuts=tuple(moving_cut(normal=n,label_rate=-q,tangent=t,boundary_velocity=p.ZERO,
                         density=density,ea=ea) for n,t in ((-1,inlet_tangent),(1,outlet_tangent)))
    force=p.ZERO
    for cut in cuts: force=add(force,sub(cut['outward_momentum_rate'],cut['traction_force']))
    power=-sum(cut['net_energy_rate'] for cut in cuts)
    return {'contact_force_on_cable':force,'reaction_on_guide':scale(force,-1),
            'required_contact_power':power,'cuts':cuts,
            'friction_feasibility_verified':False,'timeline_enabled':False}

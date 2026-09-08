"""Fixed-material cable benchmark, isolated from the person/drive timeline."""
from dataclasses import dataclass
import math
from . import stage12a3_endpoint_ports as ports

vadd, vsub, scale, dot, cross, norm = (getattr(ports.cable,k) for k in ('add','sub','scale','dot','cross','norm'))


@dataclass(frozen=True)
class Configuration:
    segments: int = 8
    length_m: float = 1.
    ea_n: float = 100.
    density_kg_per_m: float = .2
    axial_viscosity_n_s: float = .01
    gravity_m_per_s2: tuple = (0.,0.,0.)
    force_law: str = 'taut_only_candidate'

    def __post_init__(self):
        if type(self.segments) is not int or not 2 <= self.segments <= 256: raise ports.EnergyError('segments must be integer in [2,256]')
        for key in ('length_m','ea_n','density_kg_per_m'): object.__setattr__(self,key,ports.finite(getattr(self,key),key,positive=True))
        object.__setattr__(self,'axial_viscosity_n_s',ports.finite(self.axial_viscosity_n_s,'viscosity',nonnegative=True))
        object.__setattr__(self,'gravity_m_per_s2',ports.vector(self.gravity_m_per_s2,'gravity'))
        if self.force_law not in ('legacy','taut_only_candidate'): raise ports.EnergyError('unknown force law')

    @property
    def ds(self): return self.length_m/self.segments

    @property
    def masses(self):
        mass=self.density_kg_per_m*self.ds
        return (mass/2,*(mass for _ in range(self.segments-1)),mass/2)

    @property
    def maximum_dt(self):
        wave=self.ds/math.sqrt(self.ea_n/self.density_kg_per_m)
        damp=math.inf if self.axial_viscosity_n_s==0 else self.density_kg_per_m*self.ds**2/(4*self.axial_viscosity_n_s)
        return .2*min(wave,damp)


def evaluate(config, time, positions, velocities, boundary):
    """Boundary returns ((p,v,a),(p,v,a)) in a common inertial frame."""
    ends=boundary(time)
    if len(ends)!=2 or any(len(end)!=3 for end in ends): raise ports.EnergyError('two boundary position/velocity/acceleration triples required')
    ends=tuple(tuple(ports.vector(x,'boundary') for x in end) for end in ends)
    p=(ends[0][0],*positions,ends[1][0]); v=(ends[0][1],*velocities,ends[1][1])
    if len(p)!=config.segments+1 or len(v)!=len(p): raise ports.EnergyError('internal state size mismatch')
    result=ports.distributed_endpoints(ports.Endpoint(p[0],v[0]),ports.Endpoint(p[-1],v[-1]),positions,velocities,
        [config.ds]*config.segments,config.ea_n,config.axial_viscosity_n_s/config.ds,force_law=config.force_law)
    masses=config.masses; gravity=config.gravity_m_per_s2; forces=result['nodal_forces_n']
    acceleration=tuple(vadd(scale(forces[i],1/masses[i]),gravity) for i in range(1,len(p)-1))
    # Endpoint half-node masses are retained. The prescribed-boundary actuator
    # supplies inertial reaction as well as opposing cable and gravity forces.
    reactions=tuple(vsub(scale(vsub(ends[j][2],gravity),masses[i]),forces[i]) for j,i in ((0,0),(1,len(p)-1)))
    external_force=scale(gravity,sum(masses)); external_moment=ports.ZERO
    for pi,mi in zip(p,masses): external_moment=vadd(external_moment,cross(pi,scale(gravity,mi)))
    for pi,force in ((p[0],reactions[0]),(p[-1],reactions[1])):
        external_force=vadd(external_force,force); external_moment=vadd(external_moment,cross(pi,force))
    energy=result['strain_energy_j']; momentum=ports.ZERO; angular=ports.ZERO
    for pi,vi,mi in zip(p,v,masses):
        energy+=.5*mi*dot(vi,vi)-mi*dot(gravity,pi)
        momentum=vadd(momentum,scale(vi,mi)); angular=vadd(angular,cross(pi,scale(vi,mi)))
    return {'acceleration':acceleration,'p':p,'v':v,'energy_j':energy,'momentum':momentum,'angular_momentum':angular,
        'boundary_work_rate_w':sum(dot(f,vi) for f,vi in zip(reactions,(v[0],v[-1]))),
        'loss_rate_w':result['damping_power_w'],'external_force':external_force,'external_moment':external_moment,
        'peak_tension_n':max(result['segment_tensions_n']),'right_tension_n':result['segment_tensions_n'][-1]}


def simulate(config, positions, velocities, boundary, *, duration_s, dt_s, sample_stride=1):
    duration=ports.finite(duration_s,'duration',positive=True); dt=ports.finite(dt_s,'dt',positive=True)
    if dt>config.maximum_dt*(1+1e-12): raise ports.EnergyError('dt exceeds conservative wave/damping step limit')
    count=round(duration/dt)
    if count<1 or abs(count*dt-duration)>1e-10: raise ports.EnergyError('duration must contain an integer number of steps')
    if type(sample_stride) is not int or sample_stride<1: raise ports.EnergyError('invalid sample stride')
    p=tuple(ports.vector(x,'position') for x in positions); v=tuple(ports.vector(x,'velocity') for x in velocities)
    initial=evaluate(config,0.,p,v,boundary)
    work=loss=0.; impulse=angular_impulse=ports.ZERO
    maximum_energy=maximum_momentum=maximum_angular=peak=0.; samples=[]
    def shifted(base, rates, h): return tuple(vadd(x,scale(dx,h)) for x,dx in zip(base,rates))
    for tick in range(count+1):
        t=tick*dt; r=evaluate(config,t,p,v,boundary)
        energy_error=initial['energy_j']+work-loss-r['energy_j']
        maximum_energy=max(maximum_energy,abs(energy_error)); peak=max(peak,r['peak_tension_n'])
        maximum_momentum=max(maximum_momentum,norm(vsub(vsub(r['momentum'],initial['momentum']),impulse)))
        maximum_angular=max(maximum_angular,norm(vsub(vsub(r['angular_momentum'],initial['angular_momentum']),angular_impulse)))
        if tick%sample_stride==0 or tick==count:
            samples.append({'time_s':t,'right_tension_n':r['right_tension_n'],'peak_tension_n':r['peak_tension_n'],
                'energy_residual_j':energy_error,'boundary_work_j':work,'dissipation_j':loss,'positions_m':r['p']})
        if tick==count: break
        k1=r
        pv2=shifted(p,v,dt/2); vv2=shifted(v,k1['acceleration'],dt/2); k2=evaluate(config,t+dt/2,pv2,vv2,boundary)
        pv3=shifted(p,vv2,dt/2); vv3=shifted(v,k2['acceleration'],dt/2); k3=evaluate(config,t+dt/2,pv3,vv3,boundary)
        pv4=shifted(p,vv3,dt); vv4=shifted(v,k3['acceleration'],dt); k4=evaluate(config,t+dt,pv4,vv4,boundary)
        stages=(k1,k2,k3,k4); weights=(1,2,2,1)
        def weighted_vector(values):
            total=ports.ZERO
            for value,weight in zip(values,weights): total=vadd(total,scale(value,weight/6))
            return total
        p=tuple(vadd(pi,scale(weighted_vector([v[i],vv2[i],vv3[i],vv4[i]]),dt)) for i,pi in enumerate(p))
        v=tuple(vadd(vi,scale(weighted_vector([k['acceleration'][i] for k in stages]),dt)) for i,vi in enumerate(v))
        work+=sum(k['boundary_work_rate_w']*w for k,w in zip(stages,weights))*dt/6
        loss+=sum(k['loss_rate_w']*w for k,w in zip(stages,weights))*dt/6
        impulse=vadd(impulse,scale(weighted_vector([k['external_force'] for k in stages]),dt))
        angular_impulse=vadd(angular_impulse,scale(weighted_vector([k['external_moment'] for k in stages]),dt))
        if any(not math.isfinite(x) for row in p+v for x in row): raise ports.EnergyError('nonfinite dynamic state')
    return {'maximum_energy_residual_j':maximum_energy,'maximum_momentum_residual_n_s':maximum_momentum,
        'maximum_angular_momentum_residual_n_m_s':maximum_angular,'peak_tension_n':peak,'boundary_work_j':work,'dissipation_j':loss,
        'final_positions_m':p,'final_velocities_m_per_s':v,'samples':samples,'dt_s':dt,'steps':count,
        'total_mass_kg':sum(config.masses),'timeline_enabled':False,'hardware_predictive':False}


def mode_case(segments=8, dt_s=.0002):
    config=Configuration(segments=segments,axial_viscosity_n_s=0.)
    stretch=1.02; amplitude=.001
    p=tuple((stretch*i/segments+amplitude*math.sin(math.pi*i/segments),0.,0.) for i in range(1,segments))
    boundary=lambda t:((ports.ZERO,ports.ZERO,ports.ZERO),((stretch,0.,0.),ports.ZERO,ports.ZERO))
    duration=.1
    result=simulate(config,p,[ports.ZERO]*(segments-1),boundary,duration_s=duration,dt_s=dt_s,sample_stride=max(1,round(.001/dt_s)))
    omega=2*math.sqrt(config.ea_n/config.density_kg_per_m)/config.ds*math.sin(math.pi/(2*segments))
    expected=tuple(stretch*i/segments+amplitude*math.sin(math.pi*i/segments)*math.cos(omega*duration) for i in range(1,segments))
    result.update(analytic_discrete_omega_rad_per_s=omega,continuum_omega_rad_per_s=math.pi*math.sqrt(config.ea_n/config.density_kg_per_m),
        maximum_final_position_error_m=max(abs(pi[0]-xi) for pi,xi in zip(result['final_positions_m'],expected)))
    return result


def pickup_case(segments=8, dt_s=.0002, force_law='taut_only_candidate'):
    config=Configuration(segments=segments,force_law=force_law)
    duration=.15; ramp=.1
    def boundary(t):
        if t>=ramp: x,v,a=1.05,0.,0.
        else:
            u=t/ramp
            x=.95+.1*(10*u**3-15*u**4+6*u**5)
            v=.1/ramp*(30*u**2-60*u**3+30*u**4)
            a=.1/ramp**2*(60*u-180*u**2+120*u**3)
        return ((ports.ZERO,ports.ZERO,ports.ZERO),((x,0.,0.),(v,0.,0.),(a,0.,0.)))
    return simulate(config,[(.95*i/segments,0.,0.) for i in range(1,segments)],[ports.ZERO]*(segments-1),boundary,
        duration_s=duration,dt_s=dt_s,sample_stride=max(1,round(.001/dt_s)))

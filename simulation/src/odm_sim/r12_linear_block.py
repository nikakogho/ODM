"""Exact damped linear cable/termination propagation with whole-interval guards.

The energy-normalized operator is dissipative. Its eigensystem is checked;
near-defective systems are rejected instead of returning an unreliable map.
This is not a solver for changing material inventory or nonlinear contact.
"""
from dataclasses import replace
from functools import lru_cache
import numpy as np
from . import r04_termination as physical
from .stage12a2_energy_ports import finite, EnergyError


class Block:
    def __init__(self,model):
        self.model=model; self.equilibrium=model.equilibrium()
        self.mass,self.k,self.c,_,self.difference=model.operators()
        eigen,vectors=np.linalg.eigh(self.k)
        if np.min(eigen)<=0: raise EnergyError('linear stiffness is not positive definite')
        self.sqrt_k=(vectors*np.sqrt(eigen))@vectors.T
        self.inv_sqrt_k=(vectors/np.sqrt(eigen))@vectors.T
        self.inv_k=(vectors/eigen)@vectors.T
        self.node_compliance=np.diag(self.inv_k).copy()
        self.segment_compliance=np.diag(self.difference@self.inv_k@self.difference.T).copy()
        self.equilibrium_extension=self.difference@np.array(self.equilibrium.positions)-model.length/model.cells
        self.sqrt_m=np.sqrt(self.mass)
        coupling=self.sqrt_k/self.sqrt_m[None,:]
        damping=self.c/self.sqrt_m[:,None]/self.sqrt_m[None,:]
        n=model.cells; zero=np.zeros((n,n))
        self.operator=np.block([[zero,coupling],[-coupling.T,-damping]])
        self.loss_operator=np.block([[zero,zero],[zero,damping]])
        self.values,self.vectors=np.linalg.eig(self.operator)
        self.condition=float(np.linalg.cond(self.vectors))
        if self.condition>1e8: raise EnergyError('near-defective modal operator; use resolved fallback')
        self.inverse=np.linalg.inv(self.vectors)
        residual=np.linalg.norm(self.operator@self.vectors-self.vectors*self.values)/max(1.,np.linalg.norm(self.operator))
        if residual>1e-10 or max(self.values.real)>1e-8: raise EnergyError('invalid dissipative eigensystem')
        self.maps={}

    def coordinates(self,state):
        self.validate(state)
        if not state.retained or state.release_time is not None: raise EnergyError('released connector is outside fixed linear block')
        return np.concatenate((self.sqrt_k@(np.array(state.positions)-self.equilibrium.positions),self.sqrt_m*np.array(state.velocities)))

    def validate(self,state):
        if type(state.retained) is not bool: raise EnergyError('retained must be boolean')
        if len(state.positions)!=self.model.cells or len(state.velocities)!=self.model.cells: raise EnergyError('linear state dimensions')
        for value in (*state.positions,*state.velocities,state.time,state.heat,state.release_energy): finite(value,'linear state')
        if min(state.time,state.heat,state.release_energy)<0: raise EnergyError('negative state ledger')
        extensions=np.diff((0.,*state.positions))-self.model.length/self.model.cells
        extension=self.model.anchor-state.positions[-1]
        reaction=self.model.stiffness*extension-self.model.damping*state.velocities[-1]
        if np.min(extensions)<-1e-10 or extension < -1e-10 or reaction < -1e-10: raise EnergyError('state outside taut retained branch')

    def admissibility(self,state):
        """Energy norm bounds all future motion under this fixed passive model."""
        return self._bounds(self.coordinates(state))

    def _bounds(self,z):
        amplitude=float(np.linalg.norm(z)); model=self.model
        displacement=amplitude*np.sqrt(self.node_compliance)
        velocity=amplitude/self.sqrt_m
        extension_bound=amplitude*np.sqrt(self.segment_compliance)
        cable_margin=float(np.min(self.equilibrium_extension-extension_bound))
        term_extension=model.anchor-self.equilibrium.positions[-1]
        lower=model.stiffness*(term_extension-displacement[-1])-model.damping*velocity[-1]
        upper=model.stiffness*(term_extension+displacement[-1])+model.damping*velocity[-1]
        return {'admissible':bool(cable_margin>0 and lower>0 and upper<model.retention_force),
                'minimum_cable_extension_bound':cable_margin,'minimum_termination_force_bound':float(lower),
                'maximum_termination_force_bound':float(upper),'dynamic_energy':.5*amplitude*amplitude}

    def transition(self,dt):
        finite(dt,'dt',positive=True)
        if dt in self.maps: return self.maps[dt]
        exponent=np.exp(self.values*dt)
        evolution=self.vectors@np.diag(exponent)@self.inverse
        # Integrate z(t)^T Q z(t) analytically in the modal basis. This is the
        # constitutive damping integral, not a residual reassigned as heat.
        sums=self.values[:,None]+self.values[None,:]
        factors=np.empty_like(sums,dtype=complex); small=abs(sums*dt)<1e-8
        factors[small]=dt*(1+sums[small]*dt/2+(sums[small]*dt)**2/6)
        factors[~small]=np.expm1(sums[~small]*dt)/sums[~small]
        modal_loss=(self.vectors.T@self.loss_operator@self.vectors)*factors
        integral=self.inverse.T@modal_loss@self.inverse
        if max(np.max(abs(evolution.imag)),np.max(abs(integral.imag)))>1e-8: raise EnergyError('nonreal modal map')
        evolution=evolution.real; integral=(integral.real+integral.real.T)/2
        balance=np.linalg.norm(evolution.T@evolution+2*integral-np.eye(len(evolution)),ord=2)
        if balance>1e-8 or np.min(np.linalg.eigvalsh(integral)) < -1e-10:
            raise EnergyError('modal damping map failed independent passivity identity')
        self.maps[dt]=(evolution,integral)
        return evolution,integral

    def advance(self,state,dt):
        z=self.coordinates(state); bounds=self._bounds(z)
        if not bounds['admissible']: raise EnergyError('linear interval not proved clear of slack/retention events')
        evolution,integral=self.transition(dt); new=evolution@z
        heat=float(z@integral@z)
        if heat < -1e-12: raise EnergyError('negative modal dissipation')
        n=self.model.cells
        result=replace(state,positions=tuple(map(float,np.array(self.equilibrium.positions)+self.inv_sqrt_k@new[:n])),
                       velocities=tuple(map(float,new[n:]/self.sqrt_m)),time=state.time+dt,
                       heat=state.heat+max(0.,heat))
        self.validate(result)
        return result


@lru_cache(maxsize=16)
def block(model): return Block(model)

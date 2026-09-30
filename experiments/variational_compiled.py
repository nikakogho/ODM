"""Opt-in compilation of the same variational reference formulas."""
from collections import namedtuple
from functools import lru_cache
import numpy as np
from numba import njit
from numba.extending import register_jitable
from . import variational_winding as reference
from scripts.arrow_mass_solve import kernel as arrow_solve
from scripts.sparse_winding_mass import mass as sparse_mass

Parameters=namedtuple('Parameters',tuple(reference.Model.__dataclass_fields__)+('size','guide_index','swivel_index'))


@lru_cache(maxsize=128)
def parameters(model):
    return Parameters(*(np.asarray(getattr(model,k),dtype=float) if k.startswith('mesh_') else int(getattr(model,k)) if k in ('cells','size','guide_index','swivel_index') else tuple(map(float,getattr(model,k))) if isinstance(getattr(model,k),tuple) else float(getattr(model,k)) for k in Parameters._fields))


for name in ('reference_element','skew','rotation','winding_radius','radius_alpha','outlet_slope','outlet_local','kinematics','lower_kinematics','person_kinematics','mass','potential','kinetic'):
    register_jitable(getattr(reference,name))


@njit(cache=False)
def mass(model,q):return sparse_mass(model,q)


@njit(cache=False)
def potential(model,q):return reference.potential(model,q)


@njit(cache=False)
def mechanical_energy(model,q,v):return reference.kinetic(model,q,v)+reference.potential(model,q)


@njit(cache=False)
def evaluate_raw(model,q,v,force):
    # Imported formula changes must never reuse a stale on-disk wrapper cache.
    # Derive the scalar kinetic integral and one directional matrix, avoiding
    # an O(n^3)-storage mass-derivative tensor.
    matrix=sparse_mass(model,q);vc=v.astype(np.complex128);eps=1e-25
    grad=np.zeros(model.size);du=np.zeros(model.size)
    # Only rotation and material length need complex differentiation. Free
    # position gradients are local element expressions; angle phases are cyclic.
    count=7 if model.lower_mass else 4
    indices=np.empty(count+(3 if model.person_mass else 0)+(1 if model.swivel_mass else 0),dtype=np.int64)
    for i in range(4):indices[i]=3+i
    if model.lower_mass:
        for i in range(3):indices[4+i]=7+3*model.cells+i
    if model.person_mass:
        for i in range(3):indices[count+i]=model.size-5+i
    if model.swivel_mass:indices[-1]=model.swivel_index
    for i in indices:
        z=q.astype(np.complex128);z[i]+=1j*eps
        grad[i]=reference.kinetic(model,z,vc).imag/eps
        du[i]=reference.potential(model,z).imag/eps
    r,j=reference.rotation(q[3:6]);omega=j@v[3:6];arm=r@reference.outlet_local(model,q[6])
    point=q[:3]+arm;velocity=v[:3]+np.cross(omega,arm)+r@reference.outlet_slope(model)*v[6];gravity=np.asarray(model.gravity)
    for i in range(model.cells):
        h,hp,b=reference.reference_element(model,q[6],i)
        start=7+3*i;end=q[start:start+3];end_velocity=v[start:start+3];edge=end-point
        g=edge/h;kinetic_gradient=np.zeros(3)
        for zeta in (.5-.5/np.sqrt(3),.5+.5/np.sqrt(3)):
            beta=1-b-zeta*hp;material=(1-zeta)*velocity+zeta*end_velocity+beta*v[6]*g
            kinetic_gradient+=.5*model.density*beta*v[6]*material
        grad[start:start+3]+=kinetic_gradient
        if i>0:grad[start-3:start]-=kinetic_gradient
        length=np.sqrt(edge@edge);tension_gradient=np.zeros(3)
        if length>h:tension_gradient=model.ea*(length/h-1)*edge/length
        du[start:start+3]+=tension_gradient-.5*model.density*h*gravity
        if i>0:du[start-3:start]-=tension_gradient+.5*model.density*h*gravity
        point=end;velocity=end_velocity
    du[7+3*(model.cells-1):10+3*(model.cells-1)]-=model.hook_mass*gravity
    du[:3]=-(model.dry_mass+model.lower_mass+model.hook_mass+model.density*model.total_length)*gravity
    if model.person_mass:du[model.size-8:model.size-5]=-model.person_mass*gravity
    for i in range(model.cells):
        start=7+3*i;grad[:3]-=grad[start:start+3];du[:3]-=du[start:start+3]
    z=q.astype(np.complex128)+1j*eps*vc
    mdot_v=(sparse_mass(model,z)@vc).imag/eps
    rhs=force-du+grad-mdot_v
    acceleration=arrow_solve(matrix,rhs.reshape((model.size,1)),model.cells)[:,0] if model.cells>=8 else np.linalg.solve(matrix,rhs)
    return acceleration,matrix

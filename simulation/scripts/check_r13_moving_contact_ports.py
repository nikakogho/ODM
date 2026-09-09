"""Moving-cylinder power/inertia prerequisites for a future joined runtime.

Zero-thickness centerline contact reference only. This does not select the
physical drum surface versus rope pitch-radius approximation.
"""
import argparse
import hashlib
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim.r13_reporting import dumps


def skew(r): return np.array([[0.,-r[2],r[1]],[r[2],0.,-r[0]],[-r[1],r[0],0.]])


def ports(points,weights,center,guide,axis):
    count=len(points); matrix=np.zeros((3*len(weights),3*count+7)); contact_points=[]
    for i,t in enumerate(weights):
        point=(1-t)*points[i]+t*points[i+1]; contact_points.append(point); row=slice(3*i,3*i+3)
        matrix[row,3*i:3*i+3]=(1-t)*np.eye(3); matrix[row,3*(i+1):3*(i+1)+3]=t*np.eye(3)
        matrix[row,3*count:3*count+3]=-np.eye(3)
        matrix[row,3*count+3:3*count+6]=skew(point-center)
        matrix[row,-1]=-np.cross(axis,point-guide)
    return matrix,np.array(contact_points)


def mass_matrix(masses,body_mass,body_inertia,rotor_mass,rotor_inertia,offset,axis):
    count=len(masses); result=np.zeros((3*count+7,3*count+7)); result[:3*count,:3*count]=np.diag(np.repeat(masses,3))
    block=np.zeros((7,7)); block[:3,:3]=body_mass*np.eye(3); block[3:6,3:6]=body_inertia
    translation=np.zeros((3,7)); translation[:,:3]=np.eye(3); translation[:,3:6]=-skew(offset)
    rotation=np.zeros((3,7)); rotation[:,3:6]=np.eye(3); rotation[:,-1]=axis
    block+=rotor_mass*translation.T@translation+rotation.T@rotor_inertia@rotation
    result[-7:,-7:]=block
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args(); out=a.output
    if out.exists(): raise SystemExit('Refusing to overwrite port checks')
    out.mkdir(parents=True); rng=np.random.default_rng(131305); rows=[]
    for case in range(100):
        points=rng.normal(size=(5,3)); weights=rng.uniform(.05,.95,4); center=rng.normal(size=3); offset=rng.normal(size=3)*.15
        axis=rng.normal(size=3); axis/=np.linalg.norm(axis); guide=center+offset
        J,locations=ports(points,weights,center,guide,axis); force=rng.normal(size=(4,3))*100; qvelocity=rng.normal(size=22)
        generalized=J.T@force.ravel(); relative=J@qvelocity
        masses=rng.uniform(.001,.1,5); body_mass=120.; rotor_mass=2.; Ib=np.diag([8.,7.,4.]); Ir=.02*np.eye(3)+.01*np.outer(axis,axis)
        M=mass_matrix(masses,body_mass,Ib,rotor_mass,Ir,offset,axis)
        rope=qvelocity[:15].reshape(-1,3); V=qvelocity[15:18]; omega=qvelocity[18:21]; spin=qvelocity[-1]
        physical_relative=np.array([(1-t)*rope[i]+t*rope[i+1]-V-np.cross(omega,locations[i]-center)-spin*np.cross(axis,locations[i]-guide) for i,t in enumerate(weights)])
        rotor_v=V+np.cross(omega,offset); rotor_omega=omega+spin*axis
        energy=.5*np.sum(masses[:,None]*rope**2)+.5*body_mass*(V@V)+.5*omega@Ib@omega+.5*rotor_mass*(rotor_v@rotor_v)+.5*rotor_omega@Ir@rotor_omega
        # Total world torque uses the carrier generalized rotation once. The
        # relative-spin effort is not an additional external world torque.
        rope_force=generalized[:15].reshape(-1,3); body_force=generalized[15:18]; body_moment=generalized[18:21]
        W=J@np.linalg.solve(M,J.T)
        rows.append({'case':case,'relative_velocity_error':float(max(abs(relative-physical_relative.ravel()))),
            'power_error':abs(float(generalized@qvelocity-force.ravel()@relative)),
            'linear_force_error':float(np.linalg.norm(rope_force.sum(axis=0)+body_force)),
            'world_moment_error':float(np.linalg.norm(np.cross(points,rope_force).sum(axis=0)+np.cross(center,body_force)+body_moment)),
            'energy_error':abs(float(.5*qvelocity@M@qvelocity-energy)),
            'minimum_mass_eigenvalue':float(min(np.linalg.eigvalsh(M))),
            'minimum_mobility_eigenvalue':float(min(np.linalg.eigvalsh(.5*(W+W.T))))})
    gates={'velocity_map':max(r['relative_velocity_error'] for r in rows)<1e-12,
           'power_conjugacy':max(r['power_error'] for r in rows)<1e-10,'action_reaction':max(r['linear_force_error'] for r in rows)<1e-10,
           'world_moments':max(r['world_moment_error'] for r in rows)<1e-10,'owned_rotor_inertia':max(r['energy_error'] for r in rows)<1e-10,
           'positive_mass':min(r['minimum_mass_eigenvalue'] for r in rows)>0,'passive_mobility':min(r['minimum_mobility_eigenvalue'] for r in rows)>-1e-8}
    report={'rows':rows,'gates':gates,'passed':all(gates.values()),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Frozen kinematic/inertia maps only, not an integrated moving capstan or a hardware-radius validation.'}
    (out/'summary.json').write_text(dumps(report)); print(dumps(gates))

"""Floating carrier/person/elastic-support local mechanical reference.

No carrier or person coordinate is constrained. Only a world cable anchor is
fixed. The guide tangent/yaw and deployed length are frozen for this local
brake-held test. Straps retain their nonlinear tension-only force law. The
linearized modal model is NOT a launch/retrieval engine.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scipy.linalg import eigh
from scripts import artifact_json,mass_properties as mp
from experiments import variational_winding as winding
from work import n11_coupled_static as coupled


def skew(a):return np.array([[0.,-a[2],a[1]],[a[2],0.,-a[0]],[-a[1],a[0],0.]])


def section_rotation(z,L,T):
    N=np.zeros((3,12));N[0,[3,9]]=[1-z,z]
    derivative=np.array([(-6*z+6*z*z)/L,1-4*z+3*z*z,(6*z-6*z*z)/L,-2*z+3*z*z])
    N[2,[1,5,7,11]]=derivative;N[1,[2,4,8,10]]=derivative*[-1,1,-1,1]
    return T[:3,:3].T@N@T


class Model:
    def __init__(self,static,result):
        self.static=static;self.result=result;self.s=result['state'];self.size=12+static.n;self.gravity=self.s['g'];self.base_u=self.s['u'];self.person_center=static.humancom+self.s['translation'];self.Rperson=self.s['person_rotation'];self.outlet=self.s['exit']
        c=static.c;rows=[];side=c['active_side'];E=np.array(static.detail['swivel']['pivot_assembly_m']);Q0=coupled.route.swivel.align(E,np.array(static.detail['rolling_guide']['center_assembly_m']),np.array(static.detail['guide_rotor']['axis_assembly']),np.array(static.detail['swivel']['axis_assembly']),static.b0)['rotation'];Q=self.s['guide_pose']['rotation']@Q0.T
        for p in c['package']['components']:
            if p['owner']=='person_harness' or p['name'].startswith(('mount_light_','light_')) or p['name'] in (side+'_rope',side+'_projectile'):continue
            part=coupled.design.a.component(p,c['package']);pos=np.array(p['center_m']);R=np.array(p['rotation']);I=R@np.array(part.inertia_kg_m2)@R.T
            if p['name'] in static.detail['swivel']['components']:pos=E+Q@(pos-E);I=Q@I@Q.T
            rows.append((p['mass_kg'],pos,I))
        drum=next(p for p in c['package']['components'] if p['name']==side+'_drum');mass=c['cable']['density_kg_m']*(c['cable']['total_length_m']-c['cable']['initial_length_m'])
        radius=c['package']['drum']['core_radius_m']+c['package']['drum']['barrel_wall_m']+c['package']['drum']['rope_diameter_m']/2;width=c['package']['drum']['width_m']
        stored=c['cable']['total_length_m']-c['cable']['initial_length_m'];alpha=c['package']['drum']['rope_diameter_m']**2/(4*width*c['cable']['packing'])
        axial=c['cable']['density_kg_m']*(radius**2*stored+.5*alpha*stored**2);transverse=.5*axial+mass*width**2/12
        # Same axisymmetric stored-rope moments as the reduced winding model.
        rows.append((mass,np.array(drum['center_m']),np.diag([transverse,axial,transverse])))
        self.core_mass=sum(m for m,p,I in rows);self.core_center=sum(m*p for m,p,I in rows)/self.core_mass
        self.core_inertia=sum(I+m*(np.eye(3)*((p-self.core_center)@(p-self.core_center))-np.outer(p-self.core_center,p-self.core_center)) for m,p,I in rows)
        human=[mp.Component(c['person']['mass_kg'],tuple(c['person']['center_assembly_m']),tuple(map(tuple,mp.box_inertia(c['person']['mass_kg'],c['person']['dimensions_m']))))]
        human += [coupled.design.a.component(p,c['package']) for p in c['package']['components'] if p['owner']=='person_harness']
        self.human_inertia=np.array(mp.combine(human).inertia_kg_m2)
        self.samples=[]
        for member in static.members:
            spec=member['spec'];sec=coupled.beam.square_hollow_section(spec['outer_width_m'],spec['wall_m'],69e9,.33,2700.)
            for z,w in zip(*np.polynomial.legendre.leggauss(3)):
                f=(z+1)/2;B=np.zeros((3,static.full_size));H=B.copy();B[:,member['ids']]=coupled.shape_matrix(f*member['length'],member['length'],member['T']);H[:,member['ids']]=section_rotation(f,member['length'],member['T'])
                mass=spec['mass_kg']*w/2;T=member['T'][:3,:3]
                inertia=T.T@np.diag([sec['iy_m4']+sec['iz_m4'],sec['iy_m4'],sec['iz_m4']])*mass/sec['area_m2']@T
                self.samples.append((mass,(1-f)*static.nodes[member['i']]+f*static.nodes[member['j']],B,H,inertia))
        for i in sorted(set(static.eye_ids)):
            B=np.zeros((3,static.full_size));B[:,6*i:6*i+3]=np.eye(3);H=np.zeros_like(B);H[:,6*i+3:6*i+6]=np.eye(3)
            self.samples.append((.025,static.nodes[i],B,H,mp.box_inertia(.025,[.02,.025,.025])))
        self.mass=self.core_mass+static.humanmass+sum(p[0] for p in self.samples)
        if abs(self.mass-static.payload_mass)>1e-8:raise ValueError('Floating structural mass must replace, not duplicate, rigid inventory')
        self.rest=c['cable']['initial_length_m'];self.cable_k=c['cable']['ea_N']/self.rest
        self.anchor=self.outlet+self.s['b']*(self.rest+self.mass*9.81/self.cable_k)

    def evaluate(self,q,metric=True):
        m=self.static;n=self.size;q=np.asarray(q);Rc,Jc=winding.rotation(q[3:6]);Rp,Jp=winding.rotation(q[9:12]);Rp=Rp@self.Rperson;u=self.base_u.copy();u[m.active]+=q[12:]
        F=np.zeros(n);M=np.zeros((n,n));potential=.5*u@m.K@u;D=np.zeros_like(M)
        def carrier_point(p,B=None):
            local=p if B is None else p+B@u;arm=Rc@local;J=np.zeros((3,n));J[:,:3]=np.eye(3);J[:,3:6]=-skew(arm)@Jc
            if B is not None:J[:,12:]=Rc@B[:,m.active]
            return q[:3]+arm,J
        def point_mass(mass,p,J):
            nonlocal potential
            F[:]+=J.T@(mass*self.gravity);potential-=mass*self.gravity@p
            if metric:M[:]+=mass*J.T@J
        p,J=carrier_point(self.core_center);point_mass(self.core_mass,p,J)
        if metric:M[3:6,3:6]+=Jc.T@Rc@self.core_inertia@Rc.T@Jc
        for mass,p,B,H,I in self.samples:
            position,J=carrier_point(p,B);point_mass(mass,position,J)
            if metric:
                W=np.zeros((3,n));W[:,3:6]=Jc;W[:,12:]=Rc@H[:,m.active];M+=W.T@Rc@I@Rc.T@W
        pc=self.person_center+q[6:9];J=np.zeros((3,n));J[:,6:9]=np.eye(3);point_mass(m.humanmass,pc,J)
        if metric:M[9:12,9:12]+=Jp.T@Rp@self.human_inertia@Rp.T@Jp
        F[12:]-=(m.K@u)[m.active];tensions=[];extensions=[]
        for k,i in enumerate(m.eye_ids):
            B=np.zeros((3,m.full_size));B[:,6*i:6*i+3]=np.eye(3);eye,Je=carrier_point(m.nodes[i],B)
            arm=Rp@m.anchors[k];anchor=pc+arm;Ja=np.zeros((3,n));Ja[:,6:9]=np.eye(3);Ja[:,9:12]=-skew(arm)@Jp
            delta=eye-anchor;length=np.linalg.norm(delta);normal=delta/length;extension=length-m.rest[k];T=max(0.,m.stiffness[k]*extension);jac=normal@(Je-Ja)
            F-=jac*T;potential+=.5*m.stiffness[k]*max(0.,extension)**2
            if T>0:D+=m.c['straps'][k]['damping_N_s_m']*np.outer(jac,jac)
            tensions.append(T);extensions.append(extension)
        outlet,J=carrier_point(self.outlet);delta=self.anchor-outlet;length=np.linalg.norm(delta);normal=delta/length;extension=length-self.rest;T=max(0.,self.cable_k*extension)
        F+=J.T@(T*normal);potential+=.5*self.cable_k*max(0.,extension)**2
        return dict(force=F,mass=M,damping=D,potential=potential,tensions=np.array(tensions),extensions=np.array(extensions),cable_tension_N=T)

    def linearize(self,step=1e-6):
        q=np.zeros(self.size);base=self.evaluate(q);K=np.empty_like(base['mass'])
        for j in range(self.size):
            d=np.zeros(self.size);d[j]=step;K[:,j]=-(self.evaluate(d,False)['force']-self.evaluate(-d,False)['force'])/(2*step)
        eig=eigh((K+K.T)/2,base['mass'],eigvals_only=True)
        return dict(mass=base['mass'],stiffness=(K+K.T)/2,damping=base['damping'],force_residual=base['force'],
            raw_symmetry_error=float(max(abs(K-K.T).flat)),eigenvalues=eig,step=step,
            passed=max(abs(base['force']))<1e-5 and min(eig)>-1e-4 and max(abs(K-K.T).flat)<.01)


def run(source,equilibrium,output,kt=1e8,kr=1e6):
    if output.exists():raise ValueError('Fresh floating reference required')
    c=json.loads((source/'input.json').read_bytes());d=json.loads((source/'design.json').read_bytes());s=coupled.Model(c,d,json.loads(coupled.route.DETAIL.read_bytes()),kt,kr)
    r=json.loads(equilibrium.read_bytes());r['state']={k:np.array(v) if isinstance(v,list) else v for k,v in r['state'].items()};r['state']['guide_pose']={k:np.array(v) if isinstance(v,list) else v for k,v in r['state']['guide_pose'].items()}
    m=Model(s,r);rows=[m.linearize(h) for h in (2e-6,1e-6)]
    result=dict(scope=__doc__,rows=rows,passed=all(r['passed'] for r in rows),mass_kg=m.mass,coordinate_count=m.size,
        fixed_person_or_carrier_coordinates=[],guide_frozen=True,spool_length_locked=True,full_mission_qualified=False,
        source_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source/'input.json',source/'design.json',equilibrium,Path(__file__),Path(coupled.__file__),Path(winding.__file__))})
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(dict(passed=result['passed'],mass=m.mass,force=max(abs(rows[-1]['force_residual'])),symmetry=[r['raw_symmetry_error'] for r in rows],lowest_modes=rows[-1]['eigenvalues'][:8]),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--equilibrium',type=Path,required=True);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.equilibrium,x.output)

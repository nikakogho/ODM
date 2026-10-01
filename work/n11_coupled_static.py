"""Coupled small-strain support / finite-pose person static reference.

Frame strain is linear Euler-Bernoulli in carrier coordinates; person pose,
strap directions and tension-only activation are nonlinear. Carrier attitude
and finite-guide geometry satisfy total external moment balance. Fixed root
interfaces belong to the carrier, not to the world. No strap rest-length fit.
"""
import argparse,hashlib,json,math,time
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from scripts import artifact_json
from work import n11_light_suspension as design,n11_light_route_screen as route
from simulation.src.odm_sim import stage09b2_static_yoke_hardware_3d as beam


def shape_matrix(x,L,T):
    """Centreline translation interpolation, including bending end rotations."""
    z=x/L;N=np.zeros((3,12));N[0,[0,6]]=[1-z,z]
    h=[1-3*z*z+2*z**3,L*(z-2*z*z+z**3),3*z*z-2*z**3,L*(-z*z+z**3)]
    N[1,[1,5,7,11]]=h;N[2,[2,4,8,10]]=np.array(h)*[1,-1,1,-1]
    return T[:3,:3].T@N@T


class Model:
    def __init__(self,c,geometry,detail,root_translation_N_m=None,root_rotation_Nm_rad=None):
        self.c=c;self.geometry=geometry;self.detail=detail;self.nodes=[];indices={};self.members=[]
        def node(p):
            key=tuple(np.round(p,12))
            if key not in indices:indices[key]=len(self.nodes);self.nodes.append(np.array(p,dtype=float))
            return indices[key]
        roots=[]
        for m in geometry['frame_members']:
            i,j=node(m['start_m']),node(m['end_m'])
            if not m['name'].endswith('_drop'):roots.append(i)
            section=beam.square_hollow_section(m['outer_width_m'],m['wall_m'],69e9,.33,2700.)
            local,T,L,K=beam._beam_element(tuple(self.nodes[i]),tuple(self.nodes[j]),section)
            self.members.append(dict(spec=m,i=i,j=j,local=np.array(local),T=np.array(T),length=L,K=np.array(K)))
        if 'root_positions_m' in geometry:
            roots=[indices[tuple(np.round(p,12))] for p in geometry['root_positions_m']]
        self.nodes=np.array(self.nodes);self.roots=sorted(set(roots));size=6*len(self.nodes);K=np.zeros((size,size));self.samples=[]
        for m in self.members:
            ids=np.r_[np.arange(6*m['i'],6*m['i']+6),np.arange(6*m['j'],6*m['j']+6)];m['ids']=ids
            K[np.ix_(ids,ids)]+=m['K']
            for z,w in zip(*np.polynomial.legendre.leggauss(3)):
                s=(z+1)/2;B=np.zeros((3,size));B[:,ids]=shape_matrix(s*m['length'],m['length'],m['T'])
                self.samples.append((m['spec']['mass_kg']*w/2,(1-s)*self.nodes[m['i']]+s*self.nodes[m['j']],B))
        self.eye_ids=[]
        for strap in c['straps']:
            distances=np.linalg.norm(self.nodes-np.array(strap['chassis_assembly_m']),axis=1);i=int(np.argmin(distances))
            if distances[i]>1e-9:raise ValueError('Strap eye is not an owned structural node')
            self.eye_ids.append(i)
        for i in sorted(set(self.eye_ids)):
            B=np.zeros((3,size));B[:,6*i:6*i+3]=np.eye(3);self.samples.append((.025,self.nodes[i],B))
        if (root_translation_N_m is None)!=(root_rotation_Nm_rad is None):raise ValueError('Both finite root stiffnesses required')
        self.root_stiffness=None
        if root_translation_N_m is None:self.active=np.array([i for i in range(size) if i//6 not in self.roots])
        else:
            if not np.isfinite([root_translation_N_m,root_rotation_Nm_rad]).all() or min(root_translation_N_m,root_rotation_Nm_rad)<=0:raise ValueError('Positive finite interface stiffness required')
            self.root_stiffness=np.array([root_translation_N_m]*3+[root_rotation_Nm_rad]*3)
            for i in self.roots:K[6*i:6*i+6,6*i:6*i+6]+=np.diag(self.root_stiffness)
            self.active=np.arange(size)
        self.K=K;self.Kactive=K[np.ix_(self.active,self.active)];self.full_size=size;self.n=len(self.active)
        self.Kinverse=np.linalg.inv(self.Kactive)
        human=[(c['person']['mass_kg'],np.array(c['person']['center_assembly_m']))]+[(p['mass_kg'],np.array(p['center_m'])) for p in c['package']['components'] if p['owner']=='person_harness']
        self.humanmass=sum(m for m,p in human);self.humancom=sum(m*p for m,p in human)/self.humanmass
        self.anchors=np.array([np.array(c['person']['center_assembly_m'])+s['person_local_m']-self.humancom for s in c['straps']])
        self.rest=np.array([s['rest_m'] for s in c['straps']]);self.stiffness=np.array([s['stiffness_N_m'] for s in c['straps']])
        self.b0=np.array(c['cable']['direction']);self.basis=np.linalg.qr(np.column_stack((self.b0,np.eye(3))))[0][:,1:]
        # Replace exactly the added member/eye mass; do not double count it.
        owned=[p for p in c['package']['components'] if p['name'].startswith(('mount_light_','light_'))]
        if abs(sum(p['mass_kg'] for p in owned)-sum(m for m,p,B in self.samples))>1e-9:raise ValueError('Structural mass ownership mismatch')
        self.fixed=[p for p in c['package']['components'] if p['owner']=='equipment' and not p['name'].startswith(('mount_light_','light_')) and p['group']!='pneumatic_gas']
        # Keep precisely the same sealed-air payload semantics as the runtime.
        self.payload_mass,self.original_com=design.heavy.payload(c)
        self.base_moment=self.payload_mass*self.original_com-self.humanmass*self.humancom-sum(m*p for m,p,B in self.samples)
        self.yaw_parts=[p for p in c['package']['components'] if p['name'] in detail['swivel']['components']]
        E=np.array(detail['swivel']['pivot_assembly_m']);C=np.array(detail['rolling_guide']['center_assembly_m']);a=np.array(detail['swivel']['axis_assembly']);N=np.array(detail['guide_rotor']['axis_assembly'])
        original_pose=route.swivel.align(E,C,N,a,self.b0)
        self.unyaw=[(p['mass_kg'],E+original_pose['rotation'].T@(np.array(p['center_m'])-E),np.array(p['center_m'])) for p in self.yaw_parts]

    def state(self,x):
        u=np.zeros(self.full_size);u[self.active]=x[:self.n];translation=x[self.n:self.n+3];R=Rotation.from_rotvec(x[self.n+3:self.n+6]).as_matrix()
        b=self.b0+self.basis@x[-2:];b/=np.linalg.norm(b);g=-9.81*b
        anchors=self.humancom+translation+self.anchors@R.T;eyes=self.nodes[self.eye_ids]+u.reshape(-1,6)[self.eye_ids,:3]
        delta=eyes-anchors;lengths=np.linalg.norm(delta,axis=1);directions=delta/lengths[:,None];T=np.maximum(0.,self.stiffness*(lengths-self.rest));forces=T[:,None]*directions
        f=np.zeros(self.full_size)
        for i,F in zip(self.eye_ids,forces):f[6*i:6*i+3]-=F
        first=self.base_moment+self.humanmass*(self.humancom+translation)
        for mass,pos,B in self.samples:f+=B.T@(mass*g);first+=mass*(pos+B@u)
        E=np.array(self.detail['swivel']['pivot_assembly_m']);C=np.array(self.detail['rolling_guide']['center_assembly_m']);a=np.array(self.detail['swivel']['axis_assembly']);N=np.array(self.detail['guide_rotor']['axis_assembly'])
        pose=route.swivel.align(E,C,N,a,b);radius=np.linalg.norm(C-E);exit=pose['center']-radius*np.cross(pose['axis'],b)
        for mass,pos,old in self.unyaw:first+=mass*(E+pose['rotation']@(pos-E)-old)
        com=first/self.payload_mass
        human_force=forces.sum(axis=0)+self.humanmass*g;human_moment=np.cross(anchors-(self.humancom+translation),forces).sum(axis=0)
        whole_moment=np.cross(com-exit,self.payload_mass*g)
        return dict(u=u,translation=translation,person_rotation=R,b=b,g=g,anchors=anchors,eyes=eyes,lengths=lengths,tensions=T,
            structural_load=f,person_force=human_force,person_moment=human_moment,whole_moment=whole_moment,com=com,exit=exit,guide_pose=pose)

    def residual(self,x):
        s=self.state(x)
        return np.r_[(x[:self.n]-self.Kinverse@s['structural_load'][self.active])/.01,
            s['person_force']/1000.,s['person_moment']/100.,self.basis.T@s['whole_moment']/100.]

    def solve(self,seed=None):
        start=time.perf_counter();x0=np.zeros(self.n+8) if seed is None else np.array(seed,dtype=float)
        scales=np.r_[np.tile([.01]*3+[.03]*3,len(self.nodes))[self.active],[.02]*3,[.05]*3,[.03]*2]
        fit=least_squares(self.residual,x0,x_scale=scales,ftol=1e-12,xtol=1e-12,gtol=1e-12,max_nfev=120)
        s=self.state(fit.x);beam_residual=self.K@s['u']-s['structural_load'];nodes=s['u'].reshape(-1,6)
        checks=dict(converged=bool(fit.success),structural_force_residual=max(abs(beam_residual[self.active]))<1e-5,
            human_force=np.linalg.norm(s['person_force'])<1e-5,human_moment=np.linalg.norm(s['person_moment'])<1e-5,
            whole_moment=np.linalg.norm(s['whole_moment'])<1e-5,positive_straps=min(s['tensions'])>1.,
            branch_load_screen=max(s['tensions'])<1000.,small_rotation=max(np.linalg.norm(nodes[:,3:],axis=1))<.1)
        return dict(scope=__doc__,checks=checks,passed=all(checks.values()),state=s,unknowns=fit.x,
            iterations=fit.nfev,wall_s=time.perf_counter()-start,maximum_node_displacement_m=max(np.linalg.norm(nodes[:,:3],axis=1)),
            maximum_node_rotation_rad=max(np.linalg.norm(nodes[:,3:],axis=1)),
            person_translation_m=s['translation'],person_rotation_vector_rad=fit.x[self.n+3:self.n+6],
            inclination_deg=math.degrees(math.acos(float(s['b'][1]))),
            structural_residual=beam_residual,roots=self.roots,node_positions=self.nodes,
            mass_kg=self.payload_mass,rest_lengths_unchanged=True,full_mission_qualified=False,hardware_qualified=False)


def run(source,output):
    if output.exists():raise ValueError('Fresh coupled static output required')
    paths=(source/'input.json',source/'design.json',route.DETAIL,Path(__file__),Path(beam.__file__),Path(design.heavy.__file__),Path(route.swivel.__file__))
    before={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    c=json.loads((source/'input.json').read_bytes());geometry=json.loads((source/'design.json').read_bytes());m=Model(c,geometry,json.loads(route.DETAIL.read_bytes()))
    r=m.solve();r['source_hashes']=before;r['sources_unchanged']=before=={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(r),encoding='utf-8')
    print({k:r[k] for k in ('passed','checks','iterations','wall_s','maximum_node_displacement_m','person_translation_m','person_rotation_vector_rad')},flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.output)

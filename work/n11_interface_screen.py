"""Finite root-compliance sensitivity; required interface loads, not a joint rating."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scripts import artifact_json
from work import n11_coupled_static as coupled,n11_coupled_clearance as clearance


def run(source,output):
    if output.exists():raise ValueError('Fresh interface screen required')
    output.mkdir(parents=True);c=json.loads((source/'input.json').read_bytes());d=json.loads((source/'design.json').read_bytes());detail=json.loads(coupled.route.DETAIL.read_bytes());rows=[]
    for name,kt,kr in [('stiff',1e8,1e6),('nominal_assumption',1e7,1e5),('soft',1e6,1e4),('very_soft',1e5,1e3)]:
        m=coupled.Model(c,d,detail,kt,kr);r=m.solve();check=clearance.inspect(m,r['state']);r['checks']['deformed_clearance']=check['passed'];r['passed']=all(r['checks'].values());r['clearance']=check
        u=np.array(r['state']['u']).reshape(-1,6);roots=[]
        for i in m.roots:
            load=-m.root_stiffness*u[i]
            roots.append(dict(position_m=m.nodes[i],force_on_support_N=load[:3],moment_on_support_Nm=load[3:],
                translation_m=u[i,:3],rotation_rad=u[i,3:]))
        r.update(root_interfaces=roots,root_translation_stiffness_N_m=kt,root_rotation_stiffness_Nm_rad=kr,
            stiffness_source='Declared uncertainty coordinate, not measured or supplier rated',interface_hardware_qualified=False)
        (output/(name+'.json')).write_text(artifact_json.dumps(r),encoding='utf-8')
        row=dict(name=name,passed=r['passed'],checks=r['checks'],displacement_m=r['maximum_node_displacement_m'],
            minimum_strap_N=min(r['state']['tensions']),maximum_root_force_N=max(np.linalg.norm(p['force_on_support_N']) for p in roots),
            maximum_root_moment_Nm=max(np.linalg.norm(p['moment_on_support_Nm']) for p in roots),clearance_hits=check['hits'])
        rows.append(row);print(row,flush=True)
    result=dict(scope=__doc__,cases=rows,actual_joint_geometry_qualified=False,hardware_qualified=False,
        load_path='Each outboard support transfers its full six-component wrench into its existing upper frame-bar root. No ground clamp is admitted in suspended motion.',
        missing=['Root plate/fastener/weld material and mass','Local tube-wall bearing/tearout and old-frame flexibility','Supplier or measured joint stiffness and fatigue allowables'],
        source_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source/'input.json',source/'design.json',Path(__file__),Path(coupled.__file__),Path(clearance.__file__),coupled.route.DETAIL)})
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.output)

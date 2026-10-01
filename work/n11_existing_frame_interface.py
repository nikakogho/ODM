"""Necessary stiffness screen of the four inventoried solid frame-bar proxies.

Each incident bar's far end and root translation are assumed perfectly fixed.
Thus this is a generous corner-rotation stiffness for those bars alone, not
a whole-frame FE solution. Unlisted parallel load paths cannot be credited.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scripts import artifact_json


def bar_stiffness(part,E=69e9,poisson=.33):
    dimensions=np.array(part['dimensions_m']);R=np.array(part['rotation']);axis=int(np.argmax(dimensions));L=dimensions[axis];other=[j for j in range(3) if j!=axis];i,j=other
    area=dimensions[i]*dimensions[j];Ii=dimensions[i]*dimensions[j]**3/12;Ij=dimensions[j]*dimensions[i]**3/12;G=E/(2*(1+poisson))
    # Polar second moment is an upper bound on Saint-Venant torsion constant;
    # using it here deliberately makes the necessary stiffness check generous.
    values=np.zeros(3);values[axis]=G*(Ii+Ij)/L;values[i]=4*E*Ii/L;values[j]=4*E*Ij/L
    return dict(rotation_stiffness_Nm_rad=R@np.diag(values)@R.T,length_m=L,area_m2=area,
        implied_density_kg_m3=part['mass_kg']/float(np.prod(dimensions)),torsion_is_generous_upper_bound=True)


def run(source,interfaces,output):
    if output.exists():raise ValueError('Fresh old-frame screen required')
    c=json.loads((source/'input.json').read_bytes());parts={p['name']:p for p in c['package']['components'] if p['name'].startswith('frame_bar_')};rows=[]
    for side in ('left','right'):
        for face in ('front','back'):
            names=(f'frame_bar_{side}',f'frame_bar_{face}');K=sum(bar_stiffness(parts[k])['rotation_stiffness_Nm_rad'] for k in names)
            rows.append(dict(root=side+'_'+face,incident_bars=names,rotation_stiffness_upper_bound_Nm_rad=K,eigenvalues=np.linalg.eigvalsh(K)))
    result=dict(scope=__doc__,rows=rows,assumed_E_Pa=69e9,assumed_poisson=.33,
        largest_corner_stiffness_Nm_rad=max(max(r['eigenvalues']) for r in rows),
        diagnostic_stiff_interface_Nm_rad=1e6,nominal_assumption_Nm_rad=1e5,
        stiff_interface_supported_by_listed_frame=False,full_mission_admitted=False,hardware_qualified=False,
        consequence='The stiff-root floating reference is useful numerically but cannot represent the four listed bars without a separately inventoried stiffer load path. Redesign and rerun before S3.',
        limitations=['Solid rectangular inventory envelopes treated as structural bars at assumed modulus; not material certificates',
            'Far-end fixity and polar torsion bound overestimate stiffness for these bars alone',
            'No joint flexibility, local wall/fastener effects, fatigue or yield rating',
            'If other parts provide parallel structure, their actual connections and mass must be modeled'],
        source_hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source/'input.json',interfaces/'summary.json',Path(__file__))})
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(dict(maximum_upper_bound=result['largest_corner_stiffness_Nm_rad'],required_stiff_profile=1e6,mission_admitted=False),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--interfaces',type=Path,required=True);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.interfaces,x.output)

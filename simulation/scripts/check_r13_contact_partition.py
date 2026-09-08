"""Independent contact-coverage and body/force ownership checks; engine optional."""
import argparse
import hashlib
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import numpy as np
import mujoco
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_fixed_material_engine as cable
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.probe_r13_fixed_material_capstan import fixture
from simulation.scripts.run_regression import manifest


def sample(turns,chunk):
    c,force,radius,pitch=fixture(turns,64,2.)
    # Tiny inward displacement makes every wrap edge a contact candidate.
    from dataclasses import replace
    points=np.array(c.points); points[:, :2]*=.999
    c=replace(c,points=tuple(tuple(map(float,p)) for p in points))
    root=cable.document(c,1e-8,contact=True,contact_chunk_edges=chunk)
    ET.SubElement(root.find('worldbody'),'geom',type='cylinder',size=cable.numbers((radius,pitch*turns/2+.02)))
    model=mujoco.MjModel.from_xml_string(ET.tostring(root,encoding='unicode')); data=mujoco.MjData(model)
    mujoco.mj_forward(model,data)
    edges=[]; positions=[]
    for contact in data.contact:
        side=0 if contact.flex[0]>=0 else 1; f=int(contact.flex[side]); e=int(contact.elem[side])
        if f<0 or e<0: raise AssertionError('unexpected non-edge contact')
        local=model.flex_elem[model.flex_elemdataadr[f]+2*e:model.flex_elemdataadr[f]+2*e+2]
        bodies=model.flex_vertbodyid[model.flex_vertadr[f]+local]
        edges.append(tuple(map(int,bodies))); positions.append(contact.pos.copy())
    return model,data,edges,np.array(positions)


def main(out):
    if out.exists(): raise SystemExit('Refusing to overwrite partition checks')
    out.mkdir(parents=True); before=manifest(); rows=[]
    for turns in (.25,1.,6.):
        baseline=sample(turns,None)
        for chunk in (8,16,24):
            model,data,edges,pos=sample(turns,chunk); bm,bd,be,bp=baseline
            # Geometric duplicate detection is independent of local flex IDs.
            distances=np.linalg.norm(pos[:,None,:]-pos[None,:,:],axis=2); np.fill_diagonal(distances,np.inf)
            row={'turns':turns,'chunk':chunk,'contacts':len(edges),'unpartitioned_contacts':len(be),
                 'mass_exact':np.array_equal(model.body_mass,bm.body_mass),
                 'elastic_force_exact':np.array_equal(data.qfrc_passive,bd.qfrc_passive),
                 'energy_exact':np.array_equal(data.energy,bd.energy),
                 'unique_edges':len(set(edges))==len(edges),
                 'no_coincident_contacts':bool(np.min(distances)>1e-9),
                 'all_wrap_edges_present':len(edges)>=round(turns*64),
                 'below_cap_same_edges':set(edges)==set(be) if len(be)<50 else None,
                 'warnings':[int(w.number) for w in data.warning]}
            rows.append(row)
    gates={key:all(r[key] for r in rows) for key in ('mass_exact','elastic_force_exact','energy_exact','unique_edges','no_coincident_contacts','all_wrap_edges_present')}
    gates['below_cap_equivalence']=all(r['below_cap_same_edges'] is not False for r in rows)
    gates['no_runtime_warnings']=all(not any(r['warnings']) for r in rows)
    gates['sources_unchanged']=before==manifest()
    report={'rows':rows,'gates':gates,'passed':all(gates.values()),'source_manifest':before,
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'mujoco':mujoco.__version__,
            'scope':'Contact partition representation only; no dynamic passivity or self-contact claim.'}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8'); print(dumps(report))


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); main(p.parse_args().output)

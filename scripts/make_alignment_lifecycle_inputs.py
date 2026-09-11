"""Explicit changed-geometry investigation; does not alter legacy mesh cases."""
import argparse,json,sys
from dataclasses import replace,asdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import rigid_lifecycle_inputs as inputs


def create(aligned=False,duration=.02):
    prior=json.loads(Path('work/r25-viscosity6-sparse-mesh4-v1/summary.json').read_text());m=inputs.contract.restore(inputs.d.Model(inputs.w.Model(),inputs.d.electrical.from_inputs(inputs.reference())),prior['model']);rawenv=prior['environment'];springs=tuple(inputs.contract.restore(inputs.e.Spring(inputs.e.Point('upper'),inputs.e.Point('hook'),0.,0.),row) for row in rawenv['springs']);env=inputs.e.Environment(m.mechanical,springs,inputs.contract.restore(inputs.e.dissipation.Parameters(),rawenv['dissipation']));receiver=inputs.contract.restore(inputs.c.Receiver(),prior['receiver']);params=inputs.contract.restore(inputs.controller.Parameters(),prior['controller_parameters'])
    env=replace(env,bending=inputs.contract.restore(inputs.e.bending.Parameters(),rawenv['bending']),self_contact=inputs.contract.restore(inputs.e.self_contact.Parameters(),rawenv['self_contact']))
    if aligned:
        mm=replace(m.mechanical,outlet=(0.,0.,0.),person_position=(-.3,0.,0.));m=replace(m,mechanical=mm);e=inputs.e;springs=[e.Spring(e.Point('upper',(0.,y,z)),e.Point('person',(0.,y,z)),.3,10000.,100.,'tension') for y,z in ((-.15,-.2),(-.15,.2),(.15,-.2),(.15,.2))];springs.extend((e.Spring(e.Point('upper'),e.Point('person'),.2,100000.,100.,'compression'),e.Spring(e.Point('world',mm.person_position),e.Point('person'),0.,10000.,100.),e.Spring(e.Point('upper',mm.outlet),e.Point('hook'),.6,1000.,0.,'compression')));env=replace(env,mechanical=mm,springs=tuple(springs));receiver=replace(receiver,center=(3.,0.,0.))
    return inputs.document(m,env,receiver,inputs.d.initial(m,length=.3),params,name='aligned-load-path-investigation' if aligned else 'legacy-input-parity',observer='constitutive' if aligned else 'elastic',duration=duration)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--aligned',action='store_true');p.add_argument('--duration',type=float,default=.02);p.add_argument('--observer',choices=('elastic','constitutive'));p.add_argument('--dt-scale',type=float,default=1.);p.add_argument('--body-guard',action='store_true');a=p.parse_args()
    if a.output.exists():p.error('Fresh input output')
    doc=create(a.aligned,a.duration);doc['dt_scale']=a.dt_scale
    if a.observer is not None:doc['observer']=a.observer
    if a.body_guard:doc.update(schema='rigid-lifecycle-v2',body_hold=asdict(inputs.body_hold_guard.Parameters()))
    inputs.parse(inputs.contract.canonical(doc).encode())
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(inputs.contract.canonical(doc));print(a.output)

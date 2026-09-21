import json,math,unittest
import hashlib,subprocess,sys,tempfile
from pathlib import Path
from dataclasses import asdict,replace
from scripts import disc_caliper_screen as screen


class Tests(unittest.TestCase):
    def setUp(self):
        self.spec=screen.Caliper(.870*.0254,.45,2.49,
            tuple(v*.0254 for v in (0,.06,.12,.18,.24,.30,.36)),
            tuple(v*4.4482216152605 for v in (465,387,309,231,153,75,0)))
        self.kw=dict(disc_diameter_m=8*.0254,total_pad_wear_m=0.,friction_coefficient=.45,required_torque_Nm=150.)

    def test_exact_drawing_nodes_and_independent_imperial_torque(self):
        for wear,force in zip(self.spec.total_pad_wear_m,(465,387,309,231,153,75,0)):
            result=screen.assess(self.spec,**{**self.kw,'total_pad_wear_m':wear})
            self.assertAlmostEqual(result['nominal_torque_Nm'],force*(4-.870)*.1129848290276167,places=10)
            self.assertFalse(result['qualification'])

    def test_new_vs_worn_eight_inch_demand(self):
        self.assertTrue(screen.assess(self.spec,**self.kw)['nominal_demand_met'])
        self.assertFalse(screen.assess(self.spec,**{**self.kw,'total_pad_wear_m':.06*.0254})['nominal_demand_met'])

    def test_interpolation_explicit_and_no_wear_extrapolation(self):
        row=screen.assess(self.spec,**{**self.kw,'total_pad_wear_m':.03*.0254})
        self.assertAlmostEqual(row['tangential_force_per_caliper_N'],(465+387)/2*4.4482216152605)
        with self.assertRaises(ValueError):screen.assess(self.spec,**{**self.kw,'total_pad_wear_m':.37*.0254})

    def test_no_extra_friction_or_double_pad_multiplier(self):
        nominal=screen.assess(self.spec,**self.kw)
        reduced=screen.assess(self.spec,**{**self.kw,'friction_coefficient':.225})
        self.assertAlmostEqual(reduced['nominal_torque_Nm'],nominal['nominal_torque_Nm']/2)
        self.assertEqual(screen.assess(self.spec,**{**self.kw,'friction_coefficient':0.})['nominal_torque_Nm'],0.)

    def test_multiple_calipers_scale_only_nominal_force_and_caliper_mass(self):
        one=screen.assess(self.spec,**self.kw);two=screen.assess(self.spec,**self.kw,count=2)
        self.assertEqual(two['nominal_torque_Nm'],2*one['nominal_torque_Nm']);self.assertEqual(two['caliper_only_mass_kg'],4.98)

    def test_radius_is_pad_center_not_disc_edge(self):
        row=screen.assess(self.spec,**self.kw)
        self.assertAlmostEqual(row['braking_radius_m'],.079502)
        self.assertLess(row['nominal_torque_Nm'],self.spec.tangential_force_N[0]*self.kw['disc_diameter_m']/2)

    def test_invalid_scalars_and_geometry_refused(self):
        for key,value in (('disc_diameter_m',.01),('total_pad_wear_m',-1),('friction_coefficient',float('nan')),('required_torque_Nm',0),('count',True),('count',17),('friction_coefficient','0.45')):
            with self.subTest(key=key),self.assertRaises(ValueError):screen.assess(self.spec,**{**self.kw,key:value})
        with self.assertRaises(ValueError):screen.scalar(10**400)

    def test_invalid_tables_refused(self):
        for change in (dict(total_pad_wear_m=(0.,0.)),dict(tangential_force_N=(1.,2.,3.,4.,5.,6.,7.)),dict(mass_kg=-1.),dict(reference_friction=0.)):
            with self.assertRaises(ValueError):replace(self.spec,**change)

    def document(self):
        return dict(schema='disc-caliper-catalogue-v1',name='test',units='SI',specification=asdict(self.spec),
            sources=[dict(url='https://example.test',sha256='0'*64,description='Synthetic metadata fixture')])

    def test_document_roundtrip_and_unknown_duplicate_fields_refused(self):
        doc=self.document();spec,_=screen.parse(json.dumps(doc).encode());self.assertEqual(spec,self.spec)
        doc['extra']=1
        for raw in (json.dumps(doc).encode(),b'{"name":1,"name":2}',b' '*131073):
            with self.assertRaises(ValueError):screen.parse(raw)

    def test_monotonic_wear_and_radius_sweep(self):
        last=float('inf')
        for i in range(101):
            value=screen.assess(self.spec,**{**self.kw,'total_pad_wear_m':self.spec.total_pad_wear_m[-1]*i/100})['nominal_torque_Nm']
            self.assertLessEqual(value,last+1e-10);last=value
        self.assertEqual(last,0.)
        self.assertGreater(screen.assess(self.spec,**{**self.kw,'disc_diameter_m':.254})['nominal_torque_Nm'],screen.assess(self.spec,**self.kw)['nominal_torque_Nm'])

    def test_actual_catalogue_configuration_matches_converted_drawing(self):
        root=Path(__file__).resolve().parents[1]
        spec,_=screen.parse((root/'simulation/configs/pfs47-catalogue-screen.json').read_bytes())
        self.assertAlmostEqual(spec.braking_radius_offset_m,self.spec.braking_radius_offset_m,places=15)
        for a,b in zip(spec.tangential_force_N,self.spec.tangential_force_N):self.assertAlmostEqual(a,b,places=10)
        for a,b in zip(spec.total_pad_wear_m,self.spec.total_pad_wear_m):self.assertAlmostEqual(a,b,places=15)
        self.assertEqual(spec.mass_kg,self.spec.mass_kg)

    def test_cli_retains_nominal_failures_and_refuses_changed_source(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            directory=Path(folder);source=directory/'source.pdf'
            # Hash-contract stub only; no real PDF or vendor evidence is fabricated.
            source.write_bytes(b'synthetic source hash fixture')
            doc=self.document();doc['sources'][0]['sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
            spec=directory/'spec.json';spec.write_text(json.dumps(doc));out=directory/'out'
            command=[sys.executable,str(root/'scripts/run_disc_caliper_screen.py'),'--spec',str(spec),'--source-dir',str(directory),'--output',str(out)]
            result=subprocess.run(command,cwd=root,capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stderr)
            report=json.loads((out/'summary.json').read_text());self.assertEqual(report['nominal_cases_meeting_demand'],3)
            self.assertFalse(report['hardware_qualified']);self.assertTrue(report['audit_completed'])
            saved=(out/'summary.json').read_bytes()
            repeated=subprocess.run(command,cwd=root,capture_output=True,text=True,timeout=20)
            self.assertNotEqual(repeated.returncode,0);self.assertEqual((out/'summary.json').read_bytes(),saved)
            source.write_bytes(b'changed');command[-1]=str(directory/'other')
            broken=subprocess.run(command,cwd=root,capture_output=True,text=True,timeout=20)
            self.assertNotEqual(broken.returncode,0);self.assertIn('content hash',broken.stderr)
            self.assertFalse((directory/'other').exists())


if __name__=='__main__':unittest.main()

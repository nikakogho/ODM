import copy,unittest
import numpy as np
from work import n11_layout_candidates as layout


class Tests(unittest.TestCase):
    def test_inventory_and_coaxial_inputs_rebuild(self):
        c,exit=layout.candidate(reverse=True,widen=.12,relocate=True,outboard=True,balance_body=True)
        m,e,s,r=layout.a.build(c);result=layout.inspect(c,exit)
        self.assertAlmostEqual(r['total_mass_kg'],120+result['equipment_kg'],places=10)
        self.assertEqual(result['body_proxy_intersections'],[])
        self.assertLess(result['two_exit_unbalanced_pitch_Nm'],1e-7)
        self.assertGreater(np.linalg.norm(result['single_vertical_line_unbalanced_moment_Nm']),500.)
        self.assertFalse(result['full_body_equilibrium_qualified'])
        # Added wider bars are real mass, not a constant-mass dimensional edit.
        base,_=layout.candidate();self.assertGreater(result['equipment_kg'],layout.inspect(base,exit)['equipment_kg'])

    def test_no_harness_or_launch_credit_and_no_mass_fit_retuning(self):
        c,exit=layout.candidate(reverse=True,widen=.12,relocate=True,outboard=True,balance_body=True)
        frozen=copy.deepcopy(c['straps']);body=copy.deepcopy(c['person']['center_assembly_m'])
        moments=[]
        for mass in (60.,90.,120.):
            changed=copy.deepcopy(c);changed['person']['mass_kg']=mass;result=layout.inspect(changed,exit)
            self.assertEqual(changed['straps'],frozen);self.assertEqual(changed['person']['center_assembly_m'],body)
            self.assertFalse(result['full_body_equilibrium_qualified']);moments.append(result['two_exit_unbalanced_pitch_Nm'])
        self.assertGreater(max(moments),1.)

    def test_reversed_layout_retains_rejected_intersections(self):
        c,exit=layout.candidate(reverse=True);self.assertGreater(len(layout.inspect(c,exit)['body_proxy_intersections']),3)
        c,exit=layout.candidate(reverse=True,widen=.10,relocate=True,outboard=True,balance_body=True)
        self.assertEqual({r['component'] for r in layout.inspect(c,exit)['body_proxy_intersections']},{'left_disc','right_disc'})

    def test_ideal_eight_node_body_ports_balance_without_claiming_mount_structure(self):
        from work import n11_eight_branch_mount as mount
        c,r=mount.build();self.assertTrue(r['passed']);self.assertEqual(len(c['straps']),8)
        self.assertFalse(r['structural_inventory_complete']);self.assertFalse(r['full_free_equilibrium']);self.assertFalse(r['body_contact_qualified'])
        for left,right in zip(r['branches'][:4],r['branches'][4:]):self.assertAlmostEqual(left['tension_N'],right['tension_N'],places=9)


if __name__=='__main__':
    import argparse,hashlib,json,time
    from pathlib import Path
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh test evidence required')
    args.output.mkdir();paths=[Path(__file__),Path(layout.__file__),Path('work/n11_body_package_screen.py'),Path('work/n11_eight_branch_mount.py'),Path('scripts/n09_direct_package.py')]
    sources=lambda:{**layout.a.source_manifest(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    before=sources();began=time.perf_counter()
    with (args.output/'tests.log').open('w',encoding='utf-8') as log:r=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    result=dict(tests_run=r.testsRun,failures=len(r.failures),errors=len(r.errors),skips=len(r.skipped),sources_unchanged=before==sources(),sources=before,wall_s=time.perf_counter()-began,passed=r.wasSuccessful() and not r.skipped and before==sources())
    (args.output/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print({k:v for k,v in result.items() if k!='sources'})
    raise SystemExit(0 if result['passed'] else 1)

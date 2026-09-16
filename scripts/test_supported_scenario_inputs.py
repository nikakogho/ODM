import copy,json,unittest
import numpy as np
from scripts import supported_scenario_inputs as s,compiled_continuation as compiled


class ScenarioInputsTests(unittest.TestCase):
    def test_default_mass_and_complete_roundtrip(self):
        data=s.example();self.assertEqual(s.read(json.dumps(data)),data);m,state,report=s.initial(data)
        self.assertEqual(m.mechanical.dry_mass,160.);self.assertEqual(state.modes,(2,0));self.assertEqual(m.gear.circuit.kt,60/(2*np.pi*140))
        self.assertGreater(abs(report['brake_reaction_Nm']),100)

    def test_dimensions_mass_gear_and_battery_are_not_ignored(self):
        data=s.example();a,sa,ra=s.initial(data)
        data['carried_dry_mass_kg']=20.;data['mechanical']['radius']=.03;data['mechanical']['winding']['drum_width']=.12;data['gear']['ratio']=25.;data['initial_ocv_V']=48.;data['free_length_m']=2.
        b,sb,rb=s.initial(data)
        self.assertEqual(b.mechanical.dry_mass,140.);self.assertEqual(b.gear.ratio,25.);self.assertEqual(sb.physical[6],2.)
        self.assertEqual(sb.physical[14+6*b.mechanical.cells+4],48.)
        self.assertNotEqual(ra['geometry']['radius'],rb['geometry']['radius']);self.assertLess(abs(rb['brake_reaction_Nm']),abs(ra['brake_reaction_Nm']))

    def test_no_missing_hidden_fields_or_unverified_measured_label(self):
        for change in ('missing','alias','measured','boolean','capacity'):
            data=s.example()
            if change=='missing':del data['gear']['circuit']['inductance']
            elif change=='alias':data['mechanical']['dry_mass']=160.
            elif change=='measured':data['provenance']['gear']['status']='measured'
            elif change=='boolean':data['person_mass_kg']=True
            else:data['brake_capacity_Nm']=1.
            with self.assertRaises(ValueError):s.initial(data)

    def test_new_reference_compiled_continuation(self):
        data=s.example();data['carried_dry_mass_kg']=20.;data['gear']['ratio']=25.;m,state,_=s.initial(data)
        energy=s.h.accounted(m,state);commands=[dict(time=0.,duty=0.,clutch_capacity=0.,brake_capacity=data['brake_capacity_Nm'],connected=True,isolated=False,dump=False)]
        first=compiled.pack(m,state,energy,commands);last,_=compiled.advance(compiled.contract.canonical(first),1e-5);mm,ss,ee,*_=compiled.unpack(compiled.contract.canonical(last))
        self.assertEqual(mm,m);self.assertEqual(ee,energy);self.assertEqual(ss.modes,(2,0));self.assertLess(abs(s.h.accounted(mm,ss)-ee),1e-6)


if __name__=='__main__':unittest.main()

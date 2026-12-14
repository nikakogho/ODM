"""Offline checks of survey accounting and independent profile controls."""
import json
import shutil
import subprocess
import unittest

from scripts import fixed_survey as study


class FixedSurvey(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((study.ROOT/'project/fixed-survey.json').read_bytes())

    def test_paired_cases(self):
        self.assertEqual(study.changes([True,True,False,False],[False,True,True,False]),
                         dict(scaled=2,fixed=2,new=1,cleared=1,both=1,neither=1))
        with self.assertRaises(ValueError):
            study.changes([True],[False,False])
        with self.assertRaises(ValueError):
            study.summarize([{}]*29)

    def test_subgroups_and_margins(self):
        totals = self.data['overall']
        groups = self.data['byStature']
        self.assertEqual(self.data['survey_revision'],study.rig.fit_study.REVISION)
        self.assertEqual(totals['n'],5428)
        self.assertEqual(sum(g['n'] for g in groups.values()),totals['n'])
        self.assertTrue(all(g['n']>=30 for g in groups.values()))
        for key in ('scripts/fixed_survey.py','scripts/fixed_survey.js','project/rig-poses.json'):
            self.assertEqual(study.hashes()[key],self.data['hashes'][key])
        for pose in (*study.POSES,'eitherPose'):
            for layout in study.LAYOUTS:
                for metric in study.METRICS:
                    counts = totals[pose][layout][metric]
                    self.assertEqual(counts['fixed'],counts['new']+counts['both'])
                    self.assertEqual(counts['scaled'],counts['cleared']+counts['both'])
                    self.assertEqual(counts['fixed']+counts['cleared']+counts['neither'],totals['n'])
                    for k,value in counts.items():
                        self.assertEqual(value,sum(g[pose][layout][metric][k] for g in groups.values()))
                    for mode in ('scaled','fixed'):
                        self.assertLessEqual(counts[mode],totals['eitherPose'][layout][metric][mode])
        self.assertEqual(totals['standing']['trunk'],totals['standing']['pelvis'])

    def test_two_pose_limits(self):
        totals = self.data['overall']
        for pose in (*study.POSES,'eitherPose'):
            for layout in study.LAYOUTS:
                either = totals[pose][layout]['any']
                self.assertEqual((either['new'],either['cleared']),(0,0))
                self.assertEqual(either['both'],5428 if layout=='sides' else 0)
        self.assertEqual(totals['standing']['sides']['body']['both'],5428)
        self.assertEqual(totals['rightStep']['sides']['body']['both'],0)
        self.assertEqual(totals['rightStep']['sides']['harness']['both'],5428)
        self.assertEqual(totals['standing']['sides']['harness'],
                         dict(scaled=5427,fixed=5424,new=0,cleared=3,both=5424,neither=1))

    @unittest.skipUnless(shutil.which('node'),'Requires Node')
    def test_profiles_against_previous_scorer(self):
        code = """
const {profiles}=require('./project/rig-profiles');
const {poses}=require('./project/rig-poses');
const model=require('./desk/rig-model'), bands=require('./desk/rig-bands');
const {assess}=require('./scripts/carried_space');
const rows=profiles.map(p=>{
  const ref=bands.reference(p);
  const output={};
  for(const [name,q] of [['standing',model.standing()],['rightStep',poses.find(t=>t.id==='right-step')]]){
    const modes=assess(p,q,{scaled:[1,10],fixed:[1728/p.stature,10]},ref);
    output[name]={};
    for(const key of ['pelvis','trunk','sides']){
      output[name][key]={};
      for(const mode of ['scaled','fixed']){
        const {body,harness,any}=modes[mode][key];
        output[name][key][mode]={body:!!body.length,harness:!!harness.length,any};
      }
    }
  }
  return output;
});
process.stdout.write(JSON.stringify(rows));
"""
        previous = subprocess.check_output(['node','-e',code],cwd=study.ROOT,timeout=30)
        current = json.loads((study.rig.PROJECT/'rig-profiles.json').read_bytes())
        self.assertEqual(study.batch(current['profiles']),json.loads(previous))


if __name__=='__main__':
    unittest.main()

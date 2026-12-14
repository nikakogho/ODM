import json
import unittest
from scripts import panel_opposition, relax_panels, chest_rim, rim_sample, rim_density


class ChestStudy(unittest.TestCase):
    def result(self,module):
        name = module.__name__.split('.')[-1].replace('_','-')
        data = json.loads((chest_rim.ROOT/'project'/(name+'.json')).read_bytes())
        self.assertEqual(data['sources'],module.hashes())
        return data

    def test_transfers(self):
        rules = self.result(panel_opposition)
        for r in [rules['survey'],*rules['recorded'].values(),*rules['turn'].values()]:
            v = r['unanimous']
            self.assertEqual(v['eitherWorse'],0)
            self.assertEqual(v['inactive']+v['onePair']+v['twoPairs'],r['n'])
        self.assertEqual(rules['turn']['shoulders']['unanimous']['bothBetter'],1)
        self.assertEqual(rules['recorded']['shoulders']['unanimous']['bothBetter'],8538)
        results = self.result(relax_panels)['all']
        self.assertEqual([results[k]['newExceptChest'] for k in ('original','targets','fixed','moving','longer')],
                         [0,0,403,47,253])

    def test_replay(self):
        replay = self.result(chest_rim)
        for k in ('original','remesh','shift','direct'):
            v = replay['all'][k]
            self.assertEqual(v['crossing']['n'],sum(g[k]['crossing']['n'] for g in replay['byClip'].values()))
            self.assertEqual(v['equipment']['n']+v['hits']['n']+v['chest']['n'],0)
        self.assertEqual(replay['all']['direct']['edge']['worse'],13*662)
        self.assertEqual(replay['all']['direct']['either']['n'],0)
        self.assertEqual(replay['all']['original']['edge'],replay['all']['remesh']['edge'])

    def test_names_and_drawings(self):
        row = {'original':{'ends':['x'],'crossing':['y']},'direct':{'ends':['z'],'crossing':['x']}}
        flags = chest_rim.flags([row],'direct','either')
        self.assertEqual(flags['n'],1)
        self.assertEqual(flags['gained'],{'z':1})
        self.assertEqual(flags['lost'],{'y':1})
        survey = self.result(rim_sample)
        direct = survey['step']['direct']
        self.assertEqual(direct['hits']['added'],2)
        self.assertEqual(direct['hits']['removed'],1)
        self.assertEqual(direct['bothBands'],1)
        self.assertTrue(direct['priorException']['worstEdge'])
        self.assertEqual(direct['edge']['worse'],5428)
        self.assertEqual(survey['standing']['direct']['chest']['n'],169)

    def test_density(self):
        study = self.result(rim_density)
        self.assertEqual(study['selected'],3)
        self.assertEqual(study['ringChanges'],{'56':0,'112':0})
        for k,entry in study['grids'].items():
            self.assertEqual(entry['waist']['n'],3)
            self.assertEqual(entry['band']['n'],1)
            self.assertFalse(any(v['modelChanges'] for v in entry.values()))
            self.assertEqual(entry['waist']['panelChanges'],int(k!='8a'))

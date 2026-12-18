"""Use a temporary copy so the real project is never edited by these tests."""
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from desk import server


class DeskTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        for name in ('board', 'nine-trim-view', 'nine-region-view', 'nine-adjust-hit', 'nine-adjust-view', 'nine-band-view', 'nine-lower-view', 'nine-box-view', 'nine-high-view', 'nine-position-view', 'nine-reserve-view', 'nine-named-views', 'nine-turn-view', 'motion-replay', 'tilt-replay', 'span-replay', *server.TABLES):
            path = server.DATA / (name + '.json')
            (self.folder / path.name).write_bytes(path.read_bytes())
        override = patch.object(server, 'DATA', self.folder)
        override.start()
        self.addCleanup(override.stop)
        self.http = server.ThreadingHTTPServer(('127.0.0.1', 0), server.Desk)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)
        self.url = 'http://127.0.0.1:' + str(self.http.server_port)
        self.data = json.loads(self.request('/api/board')[1])
        self.task = dict(title='Desk test', owner=1, state='Next', finding='', ask='',
                         next='Verify', source='')

    def request(self, path, payload=None, origin=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.http.server_port, timeout=3)
        try:
            headers = {'Content-Type': 'application/json', 'Origin': origin or self.url}
            conn.request('POST' if payload else 'GET', path,
                         json.dumps(payload) if payload else None, headers)
            res = conn.getresponse()
            return res.status, res.read()
        finally:
            conn.close()

    def save(self, **kwargs):
        return self.request('/api/task', dict(revision=self.data['revision'], task=self.task),
                            **kwargs)[0]

    def test_cad_release(self):
        for name in server.CAD_FILES:
            status, body = self.request('/cad/' + name)
            self.assertEqual(status, 200, name)
            self.assertEqual(body, (server.ROOT / 'cad' / name).read_bytes())
        for path in ('/cad/build.py', '/cad/../AGENTS.md', '/cad/plan.json'):
            self.assertEqual(self.request(path)[0], 404)

    def test_return_matrix(self):
        rows = self.data['nine-return-matrix']['rows']
        self.assertEqual(len(rows),10)
        for dt in (.25,.5):
            cases = {(r['shape'],r['kg'],r['diagnostic']):r for r in rows if r['stepMs']==dt}
            self.assertEqual(len(cases),5)
            for shape,kg in [('short',60),('short',120),('tall',60)]:
                row = cases[shape,kg,False]
                self.assertEqual(row['endS'],24)
                self.assertGreater(row['minWallN'],0)
            stop = cases['tall',120,False]
            self.assertEqual(stop['endS'],22)
            self.assertIsNone(stop['minWallN'])
            self.assertIsNone(stop['minFloorPercent'])
            held = cases['tall',120,True]
            self.assertEqual(held['minWallN'],0)
            self.assertEqual(held['endS'],24)
            self.assertGreater(held['minFloorPercent'],99)
            self.assertEqual(stop['freeMs'],held['freeMs'])
        self.assertEqual({round(r['gearKg'],2) for r in rows},{30.51})

    def test_chest_space(self):
        data = self.data['chestSpace']
        self.assertEqual(data['dims'],[16,12,8])
        self.assertTrue(26<data['cellMm']<27)
        self.assertNotIn('nine-sweep-map',self.data)
        self.assertNotIn('nine-map-transfer',self.data)
        earlier = set()
        self.assertEqual([v['samples'] for v in data['views']],[51,122,730])
        for v,clear,volume in zip(data['views'],[420,236,153],[150,48,48],strict=True):
            excluded = set(v['blocked'])
            self.assertTrue(earlier < excluded)
            self.assertEqual(1536-len(excluded),clear)
            box = v['box']
            x,y,z = [range(a,b) for a,b in zip(box['lo'],box['hi'],strict=True)]
            cells = {i+16*(j+12*k) for i in x for j in y for k in z}
            self.assertFalse(cells&excluded)
            self.assertEqual(len(cells),volume)
            self.assertAlmostEqual(box['litres'],volume*data['cellMm']**3/1e6)
            earlier = excluded

    def test_lighter_motion(self):
        all_rows = self.data['stockMotion']
        self.assertEqual([r['carriedM'] for r in all_rows],[50,50,32,32,10,10])
        self.assertEqual([round(r['gearKg'],2) for r in all_rows[2:4]],[29.04,29.04])
        self.assertTrue(all(r['endS']==24 and r['stop'] is None and .41 < r['minWallN'] < .45
                            for r in all_rows[2:4]))
        rows = all_rows[:2]+all_rows[4:]
        self.assertEqual([r['endS'] for r in rows],[22,22,24,24])
        self.assertEqual([round(r['gearKg'],2) for r in rows],[30.51,30.51,27.23,27.23])
        self.assertEqual([r['stepMs'] for r in rows],[.25,.50,.25,.50])
        self.assertTrue(all(r['minWallN'] is None and r['stop'] for r in rows[:2]))
        self.assertTrue(all(1.65 < r['minWallN'] < 1.68 and r['stop'] is None for r in rows[2:]))
        self.assertTrue(all(r['freeMs']>53 for r in rows[2:]))

    def test_wall_transfer(self):
        rows = self.data['wallTransfer']
        self.assertEqual([r['stepMs'] for r in rows],[.25,.5])
        self.assertEqual([r['zeroMs'] for r in rows],[74.75,56.5])
        for r in rows:
            gaps = r['gapsMs']
            self.assertEqual(len(gaps),3)
            self.assertTrue(all(650<=a<b<=950 for a,b in gaps))
            self.assertEqual(sum(b-a for a,b in gaps),r['zeroMs'])
            hits = [t for t in range(0,1000,100) if any(a<=t<b for a,b in gaps)]
            self.assertEqual(hits,[800] if r['stepMs']==.25 else [])

    def test_sway_and_comparison(self):
        self.assertEqual(self.data['priceComparison'],dict(base=2900.22,larger=3038.22))
        self.assertEqual([(r['kg'],r['energy']) for r in self.data['sway']],[(60,61),(120,27)])
        for r in self.data['sway']:
            self.assertEqual([round(t*20) for t,x in r['points']],list(range(241)))
            self.assertLess(max(abs(x) for t,x in r['points']),6)

    def test_separate_third_group(self):
        saved = json.loads((self.folder/'nine-third-group.json').read_bytes())
        view = self.data['thirdFit']
        self.assertEqual([view['before'],view['after']],[r['joint60'] for r in saved['rows']])
        self.assertEqual(view['after']+sum(view[k] for k in ('geometry','storage','standing')),128)
        self.assertEqual(view['gained']-view['lost'],view['after']-view['before'])

    def test_new_drawings(self):
        result = self.data['freshFit']
        saved = json.loads((self.folder/'nine-holdout-joint.json').read_bytes())
        self.assertEqual([result['before'],result['after']],[r['joint60'] for r in saved['rows']])
        self.assertEqual(sum(result[k] for k in ('after','geometry','storage','standing')),128)
        self.assertEqual(self.data['trimPass'],109)

    def test_trimmed_storage(self):
        asset = json.loads(self.request('/api/trim-view')[1])
        self.assertEqual((self.data['trimPass'],round(self.data['trimLitres'],3)),(109,1.778))
        self.assertEqual(set(asset['variants']),{'short','middle','tall'})
        self.assertEqual(asset['reach']['id'],'adjust-hit')
        for poses in asset['variants'].values():
            self.assertEqual([p['id'] for p in poses],['stand','left-turn','right-turn','hand'])
            for pose in poses+[asset['reach']]:
                for layer in ('meshes','removed'):
                    self.assertEqual([m['group'] for m in pose[layer]],['reserve','reserve'])
                self.assertEqual({m['color'] for m in pose['removed']},{'#d57534'})

    def test_region_summary(self):
        result = self.data['regionFit']
        self.assertEqual([result[k] for k in ('drawings','geometry60','matched60','joint60')],
                         [128,116,93,89])
        self.assertEqual(result['joint60']+sum(result[k] for k in
                         ('missGeometry','missStorage','missStanding')),result['drawings'])

    def test_region_return(self):
        runs = self.data['regionReturns']
        self.assertEqual([(r['kg'],r['stepMs']) for r in runs],
                         [(60,.25),(60,.50),(120,.25),(120,.50)])
        self.assertEqual([r['freeMs'] for r in runs],[35.25,34.,54.5,53.])
        for r in runs:
            self.assertIsNone(r['stop'])
            self.assertEqual((r['endS'],r['gaps'],round(r['gearKg'],2)),(24,2,28.16))
            self.assertLess(r['peakL'],self.data['regionLitres'])
            self.assertEqual(r['beforeN']>r['wallMinN'],r['kg']==60)

    def test_region_overlay(self):
        asset = json.loads(self.request('/api/region-view')[1])
        self.assertEqual(set(asset['variants']),{'short','middle','tall'})
        self.assertEqual(asset['reach']['id'],'adjust-hit')
        for poses in asset['variants'].values():
            self.assertEqual([p['id'] for p in poses],['stand','left-turn','right-turn','hand'])
            for pose in poses+[asset['reach']]:
                self.assertEqual([m['group'] for m in pose['meshes']],['reserve','reserve'])
        field = json.loads((self.folder/'nine-region.json').read_bytes())
        self.assertAlmostEqual(self.data['regionLitres'],len(field['cells'])*field['stepMm']**3/1e6)

    def test_reach_transfer(self):
        d = self.data['handTransfer']
        self.assertEqual((d['drawings'],d['nearest'],d['tall'],d['oracle']),(108,62,88,88))
        self.assertEqual((d['short'],d['middle']),(77,50))
        self.assertEqual(round(self.data['freeVolume']['guarded'],3),1.011)
        self.assertEqual(round(self.data['freeVolume']['surface'],3),5.217)

    def test_adjust_conflict(self):
        raw = json.loads(self.request('/api/adjust-hit')[1])['conflict']
        self.assertEqual((raw['profile'],raw['clip'],raw['frame']),('tall','01_04',3817))
        self.assertEqual(sum(m['group']=='reserve' for m in raw['meshes']),2)
        self.assertEqual(sum(m['group']=='gear' for m in raw['meshes']),9)

    def test_adjust_overlay(self):
        asset = json.loads(self.request('/api/adjust-view')[1])
        self.assertEqual(set(asset['variants']),{'short','middle','tall'})
        for poses in asset['variants'].values():
            self.assertEqual([p['id'] for p in poses],['stand','left-turn','right-turn','hand'])
            for pose in poses:
                self.assertEqual([m['group'] for m in pose['meshes']],['reserve','reserve'])

    def test_band_conflict(self):
        raw = json.loads(self.request('/api/band-view')[1])['conflict']
        self.assertEqual((raw['profile'],raw['clip'],raw['frame']),('tall','01_02',1318))
        self.assertEqual(sum(m['group']=='reserve' for m in raw['meshes']),2)
        self.assertEqual(sum(m['group']=='gear' for m in raw['meshes']),9)

    def test_lower_overlay(self):
        asset = json.loads(self.request('/api/lower-view')[1])
        self.assertEqual(set(asset['variants']),{'short','middle','tall'})
        for poses in asset['variants'].values():
            self.assertEqual([p['id'] for p in poses],['stand','left-turn','right-turn','hand'])
            for pose in poses:
                self.assertEqual([m['group'] for m in pose['meshes']],['reserve','reserve'])

    def test_storage_overlay(self):
        asset = json.loads(self.request('/api/box-view')[1])
        self.assertEqual(set(asset['variants']),{'short','middle','tall'})
        for poses in asset['variants'].values():
            self.assertEqual([p['id'] for p in poses],['stand','left-turn','right-turn','hand'])
            for pose in poses:
                mesh, = pose['meshes']
                self.assertEqual(mesh['group'],'reserve')
        missed = asset['conflict']
        self.assertEqual((missed['clip'],missed['frame']),('01_02',790))
        self.assertEqual(sum(m['group']=='reserve' for m in missed['meshes']),1)

    def test_position_overlay(self):
        position = json.loads(self.request('/api/position-view')[1])['variants']
        high = json.loads(self.request('/api/high-view')[1])
        expected = {'front-wide','front-compact','rear-wide','rear-compact'}
        self.assertEqual(set(position),expected)
        for name,records in self.data['nine-location-link'].items():
            self.assertEqual(set(records),expected|{'sides','raised'})
            self.assertEqual(records['sides']['poses'],self.data['nine-reserve'][name])
            self.assertEqual(records['raised']['poses'],3 if name=='short' else 2)
            self.assertIn('C / body / L hand',records['raised']['hits'][3])
            self.assertEqual(records['raised']['hits'][:3],[[],[],[]])
            self.assertIsNone(records['raised']['minimumKg'])
            self.assertEqual([p['id'] for p in high[name]],['stand','left-turn','right-turn','hand'])
            extra = high[name][3]
            self.assertEqual(set(extra['alternatives']),expected|{'sides'})
            self.assertEqual(sum(m['group']=='gear' for m in extra['meshes']),9)
            for key in expected:
                self.assertEqual([p['id'] for p in position[key][name]],['stand','left-turn','right-turn'])
                self.assertEqual(bool(records[key]['hits'][0]),key.startswith('rear-'))
                self.assertEqual(len(extra['alternatives'][key]),1)
                self.assertEqual(records[key]['frameMm'] is None,name=='middle')

    def test_reserve_view(self):
        code,body = self.request('/api/reserve-view')
        self.assertEqual(code,200)
        views = json.loads(body)
        self.assertEqual(self.data['nine-reserve'],dict(short=46,middle=45,tall=44))
        for name in self.data['nine-reserve']:
            self.assertEqual([p['id'] for p in views[name]],['stand','left-turn','right-turn'])
            for pose in views[name]:
                self.assertEqual(len(pose['meshes']),2)
                for mesh in pose['meshes']:
                    self.assertEqual(mesh['group'],'reserve')
                    self.assertEqual(len(mesh['positions']),len(mesh['normals']))
                    self.assertEqual(len(mesh['indices']),36)

    def test_named_views(self):
        code,body = self.request('/api/named-views')
        self.assertEqual(code,200)
        views = json.loads(body)
        profiles = self.data['nine-profile-link']
        self.assertEqual([r['shape'] for r in profiles],['short','middle','tall'])
        for profile in profiles:
            name = profile['shape']
            if name=='middle':
                self.assertEqual(profile['runs'],[])
                continue
            view = views[name]
            self.assertEqual((name,profile['planeMm']),(view['profile'],view['planeMm']))
            self.assertEqual([p['id'] for p in view['poses']],['stand','left-turn','right-turn'])
            for pose in view['poses']:
                self.assertEqual(sum(m['group']=='gear' for m in pose['meshes']),9)
                self.assertEqual({m['name'] for m in pose['meshes'] if m['group']=='hip'},{'R hip'})
        self.assertEqual([(r['shape'],r['kg']) for r in self.data['nine-mid']],[('tall',90)]*2)

    def test_turn_view(self):
        for group in ('old','all'):
            self.assertEqual(self.data['nine-turn-joint'][group],dict(baseline=103,right=108,paired=108))
        code,body = self.request('/api/turn-view')
        self.assertEqual(code,200)
        model = json.loads(body)
        self.assertEqual((model['profile'],model['planeMm'],model['stepMm']),('middle',155,10))
        self.assertEqual([p['id'] for p in model['poses']],['stand','left-turn','right-turn'])
        for pose in model['poses']:
            meshes = pose['meshes']
            self.assertEqual(sum(m['group']=='gear' for m in meshes),9)
            self.assertEqual({m['name'] for m in meshes if m['group']=='hip'},{'R hip'})
            for mesh in meshes:
                self.assertEqual(len(mesh['positions']),len(mesh['normals']))
                self.assertEqual(len(mesh['indices'])%3,0)
                self.assertGreaterEqual(min(mesh['indices']),0)
                self.assertLess(max(mesh['indices'])*3,len(mesh['positions']))

    def test_department_ownership(self):
        board = self.data['board']
        names = [r['name'] for r in board['roles']]
        self.assertEqual(names[:4], ['Project lead','Fit & design','Evidence','Cost & sourcing'])
        self.assertEqual(names[4:6], ['Motion','Systems integration'])
        self.assertTrue(all(0 <= t['owner'] < len(names) for t in board['tasks']))
        for doc in ('nine-row-motion.md','nine-drive-gap.md','nine-cost-room.md',
                    'nine-contact.md','nine-donning.md','nine-loss-cross.md',
                    'nine-delay.md','nine-sample.md','nine-fit-misses.md','nine-package.md',
                    'nine-duty.md','nine-reuse-evidence.md','nine-hip-cell.md','nine-hip-joint.md'):
            self.assertEqual(self.request('/docs/'+doc)[0], 200)
        self.task.update(owner=5, source='nine-drive-gap.md')
        self.assertEqual(self.save(), 200)
        new = json.loads(self.request('/api/board')[1])['board']['tasks'][-1]
        self.assertEqual((new['owner'],new['source']), (5,'nine-drive-gap.md'))

    def test_persistence_conflict_and_history(self):
        self.assertEqual(self.save(), 200)
        self.assertEqual(self.save(), 409)
        self.data = json.loads(self.request('/api/board')[1])
        self.task = self.data['board']['tasks'][-1]
        self.task.update(state='Done', finding='Recorded')
        self.assertEqual(self.save(), 200)
        persisted = json.loads((self.folder / 'board.json').read_bytes())
        self.assertEqual(persisted['tasks'][-1]['finding'], 'Recorded')
        self.assertEqual(persisted['history'][0]['before']['state'], 'Next')

    def test_invalid_input_and_cross_site_write(self):
        for _ in range(12):
            self.assertEqual(self.save(origin='https://example.org'), 403)
        for key, value in [('owner', -1), ('state', 'Done'), ('title', ' '),
                           ('source', '../README.md'), ('id', False)]:
            with patch.dict(self.task, {key: value}):
                self.assertEqual(self.save(), 400)
        self.assertEqual(self.data['revision'], server.snapshot()[1])
        self.assertEqual(self.request('/docs/../README.md')[0], 404)

    def test_full_body_overview(self):
        chart = self.data['harness-height']
        self.assertEqual(chart['sample_n'], self.data['fit']['sample_n'])
        self.assertEqual(chart['charts']['expert']['best']['3']['excluded_n'], 11)
        self.assertEqual(chart['charts']['avao']['best']['2']['excluded_n'], 403)
        home = self.request('/')[1]
        self.assertEqual(len(self.data['body-sizes']['profiles']), 7)
        self.assertEqual(len(self.data['body-balance']['rows']), 9)
        self.assertEqual(self.data['body-panels']['straight']['free']['any'], 0)
        self.assertEqual(self.data['body-motion']['frames'], 101)
        self.assertEqual(self.data['harness-omit']['n'], chart['sample_n'])
        self.assertEqual(self.data['harness-chart']['summary']['min_changed'], 89)
        self.assertEqual([r['counts']['bands'] for r in self.data['body-step']['variants']], [314, 186, 459])
        self.assertEqual(len(self.data['rig-profiles']['profiles']), 13)
        self.assertEqual(len(self.data['rig-poses']['poses']), 16)
        self.assertEqual(self.data['rig-comparison']['pooled']['n'], 208)
        self.assertEqual(self.data['rig-replay']['variants']['wrap']['overall']['sampled']['body'], 11)
        self.assertEqual(self.data['rig-population']['overall']['bodyOrSelf'], 292)
        self.assertEqual(self.data['rig-bands']['sampled']['n'], 8606)
        self.assertIsNone(self.data['carried-mass']['wearableKg'])
        self.assertTrue(self.data['carried-balance']['baseline_reproduced'])
        self.assertEqual(len(self.data['carried-balance']['rows']), 12)
        self.assertEqual(len(self.data['carried-split']['rows']), 8)
        self.assertEqual(len(self.data['carried-reverse']['rows']), 12)
        self.assertEqual(len(self.data['carried-light']['rows']), 18)
        self.assertEqual(len(self.data['carried-middle']['rows']), 18)
        self.assertEqual(len(self.data['segment-identity']['groups']), 3)
        self.assertEqual(len(self.data['band-settings']['byBuild']), 13)
        self.assertEqual(self.data['band-settings']['moving']['n'], 208)
        self.assertEqual(self.data['band-replay']['sampled']['n'], 8606)
        self.assertTrue(self.data['panel-spacing']['sampled']['full']['retained'])
        self.assertEqual(self.data['shoulder-shape']['sampled']['medium']['original-original']['total'], 78)
        self.assertEqual(self.data['anchor-fine']['sampled']['27']['harness']['added'], 3)
        self.assertNotIn('byBuild', self.data['width-check'])
        self.assertEqual(self.data['belt-joint']['height'], 4.5)
        self.assertEqual(self.data['front-survey']['two']['headOrNeck'], 25)
        self.assertEqual(self.data['front-survey']['medium']['headOrNeck'], 39)
        self.assertEqual(self.data['choice-motion']['three']['original']['limb'], 248)
        self.assertEqual(self.data['thigh-choice']['selection']['baseline']['switches'], 228)
        self.assertEqual(self.data['thigh-choice']['survey']['after'], 733)
        self.assertEqual(self.data['share-exception']['byModel']['shoulders']['both'], 1783)
        self.assertEqual(self.data['path-clips']['combined']['recorded'], 596)
        self.assertEqual(self.data['path-clips']['combined']['quarter'], 900)
        self.assertEqual(self.data['pair-clearance'],dict(frames=7910,count=18))
        flank = self.data['flank-report']
        self.assertEqual((flank['frames'],len(flank['limits'])),(7910,14))
        self.assertAlmostEqual(flank['offset'],82.19232,places=4)
        lateral = self.data['lateral-report']
        self.assertEqual((lateral['frames'],lateral['excluded'],len(lateral['limits'])),(7910,14,14))
        self.assertEqual(lateral['front'],4.8)
        self.assertEqual(len(self.data['divided-report']['items']),17)
        self.assertEqual(self.data['divided-report']['sample']['overlap'],702)
        self.assertEqual(self.data['posture-side']['balanced'],182)
        self.assertEqual(self.data['posture-side']['counts']['turned']['crossed'],204)
        self.assertEqual(len(self.data['spatial-start']),31)
        self.assertEqual(len(self.data['spatial-sweep']),14)
        self.assertEqual(len(self.data['segment-results']),18)
        self.assertEqual(len(self.data['segment-depth']['cases']),14)
        self.assertEqual(self.data['segment-inventory']['boxes']['upperEntries'],17)
        movement = self.data['pack-tilt']
        self.assertEqual(movement['original'],dict(half=3,two=438,small=2,large=168))
        for k in ('alternative','replay'):
            self.assertEqual(set(movement[k].values()),{0})
        rear = self.data['pack-rear']
        self.assertEqual(rear['original'][0],3611)
        self.assertEqual(rear['alternative'][0],114)
        self.assertEqual(rear['replay'][0],18)
        for k in ('original','alternative','replay'):
            self.assertEqual(len(rear[k]),rear['firstMm']+1)
            self.assertEqual(rear[k][-1],0)
        self.assertEqual(self.data['pack-frames']['pivot']['bottom']['any'], 18)
        self.assertEqual(self.data['pack-frames']['n'], 102830)
        self.assertAlmostEqual(self.data['pack-offset']['60']['up'], 40.30042)
        self.assertAlmostEqual(self.data['block-volume']['pairLitres'], 5.70712522)
        self.assertEqual(self.data['block-fit']['turned']['litres'], 41.6)
        self.assertEqual(self.data['pack-motion']['smallest']['any'], 72)
        self.assertEqual(self.data['pack-height']['left-bent']['turned']['centre'], 3857)
        self.assertEqual(self.data['pack-height']['left-bent']['turned']['bottom'], 0)
        self.assertEqual(self.data['belt-front']['0']['waist'], 3)
        self.assertEqual(self.data['belt-front']['13.5']['waist'], 0)
        self.assertEqual(self.data['belt-front']['18']['first'], 0)
        self.assertEqual(self.data['front-motion']['recorded']['0']['new'], 0)
        self.assertEqual(self.data['panel-opposition'], 5418)
        self.assertEqual(self.data['chest-rim']['step']['direct']['crossing'], 1)
        self.assertEqual(self.data['chest-rim']['recorded']['remesh']['crossing'], 7835)
        self.assertEqual(self.data['chest-rim']['standing']['original']['chest'], 169)
        self.assertEqual(self.data['share-grid']['survey']['partial']['bothBetter'], 86848)
        sizing = self.data['path-fallback']
        self.assertEqual(sizing['switched'], 1009)
        self.assertEqual(sizing['motion']['bothBetter'], 772)
        self.assertEqual(self.data['step-replay']['standing']['small']['bothApart'], 228)
        turn = self.data['turn-check']
        self.assertEqual(turn['28']['harness']['after'], 91)
        self.assertEqual(turn['28']['newHip'], 54)
        self.assertEqual(turn['56']['newHip'], 86)
        self.assertEqual(turn['56']['smaller'], 11)
        self.assertEqual(self.data['head-holdout']['all']['moving']['median'], 3.86)
        self.assertEqual(self.data['head-zero']['all']['other']['long'], 428)
        self.assertEqual(self.data['head-control']['base']['three']['alone'], 178)
        self.assertEqual(self.data['shoulder-front']['medium']['original-original']['total'], 78)
        self.assertIn('middle', self.data['belt-joint']['byBuild'])
        self.assertEqual(self.data['belt-curve']['sampled']['28']['0']['body']['pairs']['L thigh'], 76)
        self.assertNotIn('byBuild', self.data['belt-curve'])
        self.assertEqual(self.data['belt-between']['between']['n'], 94224)
        self.assertNotIn('byBuild', self.data['belt-between'])
        for grid in ('28', '56'):
            survey = self.data['current-survey'][grid]
            self.assertEqual(survey['either']['n'], 5428)
            self.assertEqual(len(survey['byMass']), 7)
        self.assertEqual(self.data['waist-width']['sampled']['27']['harness']['total'], 505)
        self.assertEqual(self.data['waist-anchor']['sampled']['n'], 8606)
        self.assertEqual(self.data['waist-rims']['viewer']['standing']['direct']['upper']['total'], 0)
        self.assertEqual(self.data['rim-edges']['sampled']['n'], 8606)
        self.assertEqual(self.data['band-joins']['sampled']['28']['upperWaist']['drift']['changed'], 3802)
        self.assertEqual(self.data['waist-ring']['sampled']['shared']['upper']['total'], 2760)
        self.assertEqual(self.data['torso-markers']['sampled']['n'], 8606)
        self.assertEqual(self.data['torso-holdout']['pooled']['T10']['n'], 662)
        self.assertEqual(self.data['carried-space']['sampled']['n'], 8606)
        motion = self.data['carried-motion']
        self.assertEqual(motion['pooled'][0], motion['alongTorso'][0])
        self.assertEqual([motion[k][1]['counts']['any'] for k in ('pooled', 'alongTorso')], [135, 19])
        fixed = self.data['fixed-motion']['sampled']
        self.assertEqual(fixed['n'], 8606)
        self.assertEqual(fixed['fixed']['fit']['any'], 2762)
        self.assertEqual(fixed['fixed']['pivot']['any'], 0)
        self.assertEqual(self.data['fixed-rise'][3]['pivot']['any'], 65)
        joint = self.data['fixed-joint']['cases']
        self.assertEqual(joint['torso']['pivot']['harness'], 5427)
        self.assertEqual(joint['pelvis']['pivot']['gear'], 2085)
        self.assertEqual(self.data['hand-replay']['bent']['n'],858)
        self.assertEqual(len(self.data['wrist-replay']['arms']),16)
        self.assertEqual(self.data['leg-drop']['sampled']['half']['harness']['total'],830)
        self.assertEqual(self.data['leg-gap-survey']['either']['quarterMatched']['harness']['total'],2357)
        self.assertEqual(self.data['arm-sections']['cells']['original']['original']['hits'],1839)
        self.assertEqual(self.data['chest-shapes']['sampled']['tapered']['chest']['total'],261)
        comparison = self.data['combined']
        self.assertEqual(comparison['sampled']['original']['combined']['harness']['total'], 591)
        self.assertEqual(comparison['sampled']['midpoint']['combined']['harness']['total'], 463)
        self.assertEqual(comparison['survey']['either']['harness']['total'], 943)
        thighs = self.data['thigh-shape']['all']['standing']['1.2']
        self.assertEqual((thighs['bands'], thighs['both'], thighs['bandsOnly']), (694, 466, 228))
        for name in ('divided-boxes.js', 'divided-view.js', 'posture-view.js', 'side-boxes.js', 'pack-size.js', 'pack-view.js', 'chest-rim.js', 'belt-front.js', 'front-view.js', 'leg-choice-view.js', 'head-view.js', 'shoulder-blend.js', 'setting-view.js', 'shoulder-front.js', 'belt-curve.js', 'shoulder-shape.js', 'shoulder-view.js', 'waist-width.js', 'waist-anchor.js', 'waist-rims.js', 'rim-view.js', 'rig-joins.js', 'waist-ring.js', 'join-view.js', 'torso-view.js', 'panel-spacing.js', 'balance-view.js', 'thigh-view.js', 'chest-view.js', 'arm-view.js', 'hand.js', 'hand-view.js', 'fixed.js', 'carried.js', 'rig-model.js', 'rig-panels.js', 'rig-audit.js', 'leg-audit.js', 'rig-view.js', 'rig-bands.js',
                     'system-view.js', 'body-map.js', 'body-motion.js', 'system-view.css'):
            self.assertIn(name.encode(), home)
            self.assertEqual(self.request('/'+name)[0], 200)
        for name in ('thigh-shape', 'combined', 'chest-edges', 'arm-sections', 'leg-conflicts', 'leg-drop', 'leg-gap', 'hand-coverage', 'hand-replay', 'waist-axis', 'waist-tilt', 'waist-joint', 'fixed-motion', 'fixed-between', 'fixed-survey',
                     'nine-row-motion', 'nine-row-choice', 'nine-bands-together', 'nine-system-gaps', 'nine-remaining', 'nine-chest-dip', 'nine-depth-stance', 'nine-heel-evidence', 'nine-depth-fit', 'nine-depth-lower', 'nine-depth', 'nine-scope', 'nine-near', 'nine-return-review', 'nine-reverse', 'nine-dwell', 'nine-heel', 'nine-weighted', 'nine-foot', 'nine-stance', 'nine-stance-review', 'nine-load', 'nine-pack', 'nine-power', 'nine-weights', 'nine-ledger', 'nine-expand', 'nine-warning', 'nine-observe', 'nine-revised', 'nine-both', 'nine-levels', 'nine-radii', 'nine-spans', 'nine-bends', 'nine-grip', 'nine-elbow', 'nine-bias', 'nine-recovery', 'nine-floor', 'nine-trip', 'nine-rise', 'nine-hold', 'nine-branch', 'nine-ends', 'nine-spacing', 'nine-detour', 'nine-pull', 'nine-divide', 'nine-pair', 'small-stop', 'small-brake', 'nine-pelvis', 'nine-stagger', 'nine-column', 'nine-replay', 'nine-groups', 'nine-balance', 'nine-regression', 'nine-shift', 'nine-second', 'nine-clip', 'nine-motion', 'nine-boxes', 'box-audit', 'band-turn', 'chest-turn', 'chest-entry', 'panel-chest', 'panel-pilot', 'panel-range', 'panel-waist', 'panel-ends', 'panel-proportions', 'stance-scale', 'entry-panels', 'split-motion', 'layout-split', 'brake-options', 'harness-room', 'free-motion', 'contact-work', 'late-floor', 'floor-ramp', 'floor-line', 'floor-refine', 'floor-interrupt', 'return-clearance', 'lower-stop', 'stop-room', 'technic-budget', 'mass-trip', 'fit-budget', 'shared-pickup', 'limited-stop', 'stop-cost', 'joint-cost', 'stance-return', 'floor-return', 'continuous-climb', 'drive-transfer', 'timed-floor', 'foot-response', 'slip-path', 'posture-path', 'start-floor', 'ascent-panels', 'panel-spans', 'size-choice', 'size-spans', 'torso-hold', 'lower-ascent', 'line-inventory', 'slower-climb', 'frame-fit', 'fixed-ascent', 'fixed-entry', 'entry-distance', 'contact-entry', 'midpoint', 'shared-depth', 'soft-contact', 'start-shift', 'charge-replay', 'return-energy', 'drive-window', 'floor-response', 'sole-return', 'light-gear', 'geared-screen', 'basket-limits', 'single-motor', 'equal-motion', 'descent-loss', 'return-trip', 'guided-fit', 'contact-fit', 'wide-contact', 'light-pulse-response', 'twist-response', 'high-response', 'end-routes', 'high-start', 'high-paths', 'pull-locations', 'pull-occupancy', 'fixed-bends', 'arm-gaps', 'bent-support', 'endpoint-review', 'rear-start', 'waist-route', 'shoulder-travel', 'reach-paths', 'torso-routes', 'line-clearance', 'raised-response', 'pulse-response', 'common-command', 'roll-timing', 'roll-response', 'central-pull', 'turn-travel', 'drive-prices', 'system-screen', 'slide-ranges', 'shift-study', 'light-balance', 'drive-comparison', 'reference-weight', 'loaded-study', 'packed-study', 'adjust-study', 'side-study', 'rear-study', 'front-share', 'cargo', 'approach-range', 'approach-study', 'traction-motion', 'traction-support', 'traction-ledger', 'weight-study', 'pair-clearance', 'flank', 'divided', 'posture', 'spatial-start', 'segment-results', 'pack-tilt', 'pack-rise', 'pack-frames', 'pack-offset', 'block-volume', 'belt-front', 'chest-rim', 'panel-opposition', 'panel-share', 'path-clips', 'step-replay', 'path-menu', 'turn-check', 'hip-origin', 'head-motion', 'choice-motion', 'shoulder-front', 'panel-exception', 'current-survey', 'belt-curve', 'shoulder-map', 'waist-width', 'waist-rims', 'band-joins', 'torso-markers', 'panel-motion', 'band-settings', 'carried-middle', 'carried-reverse', 'carried-split', 'carried-peak', 'carried-space', 'carried-mass', 'carried-motion', 'carried-balance',
                     'rig-comparison', 'rig-adjust', 'rig-replay', 'rig-profiles', 'rig-poses',
                     'full-body-catalogue', 'system-scope', 'full-body-evidence', 'harness-height',
                     'body-motion', 'body-sizes', 'body-balance', 'body-sections', 'body-crossings',
                     'body-lateral', 'body-start', 'body-registration', 'body-regions',
                     'harness-shoulders', 'harness-design-sources', 'harness-measurements',
                     'harness-motion-sources', 'harness-chart', 'harness-research'):
            self.assertEqual(self.request('/docs/'+name+'.md')[0], 200)

    def test_vest_viewer(self):
        self.assertEqual(len(self.data['fit-forms']['forms']), 5)
        sample = self.data['fitSweep']
        self.assertEqual((sample['total'], sample['independent'], sample['linked']), (5428, 1535, 3465))
        self.assertGreater(sample['k'], 0)
        self.assertEqual((sample['hip'], sample['fixed'], sample['preferred']), (314, 669, 'hip'))
        self.assertAlmostEqual(self.data['waistShape']['maximumMm'], 38.906452)
        home = self.request('/')[1]
        for asset in ('fit-view.js', 'fit-view.css', 'fit-render.js', 'fit-glb.js',
                      'fit-intersections.js', 'fit-model.js', 'fit-flare.js'):
            self.assertEqual(self.request('/' + asset)[0], 200)
            if asset != 'fit-intersections.js':
                self.assertIn(asset.encode(), home)
        for name in ('fit-shell', 'fit-forms', 'waist-shape'):
            self.assertEqual(self.request('/docs/'+name+'.md')[0], 200)
        self.assertEqual(self.request('/scripts/fit_intersections.js')[0], 404)

    def test_replays(self):
        comparison = self.data['climbs']
        self.assertTrue(comparison['retained'])
        cases = comparison['cases']
        self.assertEqual([(r['kg'], r['step_ms']) for r in cases],
                         [(60, .25), (90, .5), (120, .25)])
        self.assertEqual([round(r['fixed_tilt_s'], 2) for r in cases], [4.42, 3.86, 3.58])
        for case in cases:
            self.assertTrue(case['moving_ok'] and case['pair_ok'])
            self.assertGreater(case['pair_minimum'], .1)
            self.assertAlmostEqual(case['pair_rise_m'], .5, delta=.01)
        self.assertEqual(comparison['masses'], list(range(60,121,10)))
        for key in ('motion', 'tilt', 'span'):
            status, content = self.request('/api/' + key)
            self.assertEqual(status, 200)
            self.assertEqual(content, (self.folder / (key + '-replay.json')).read_bytes())
            self.assertNotIn(key, self.data)
        for asset in ('climb-scene.js', 'climb.js', 'climb.css'):
            self.assertEqual(self.request('/' + asset)[0], 200)

    def test_mid_climb_balance(self):
        series = self.data['climbs']['balance']
        self.assertFalse(series['verified'])
        self.assertEqual(series['incomplete'],6)
        refined = series['refined']
        self.assertFalse(refined['accepted'])
        self.assertEqual(refined['conflict']['t_s'],4)
        self.assertGreater(refined['conflict']['angle_rad'],refined['limit'])
        self.assertTrue(all(p['agreement'] for p in refined['pairs']))
        self.assertEqual([p['tilt_s'] for p in refined['pairs']],[None,None,5.28,4.0])
        self.assertEqual((series['zero'],series['tilt']),(2.18,4.0))
        for direction in ('positive','negative'):
            self.assertEqual([t for t,_ in series[direction]],[i/50 for i in range(75,201)])
        self.assertEqual(series['positive'][0],series['negative'][0])
        self.assertEqual(series['positive'][-1][1],0)
        self.assertAlmostEqual(series['negative'][-1][1],38.7,delta=.1)
        for name in ('span-disturbance','span-proxy','span-bounds','span-offset','frame-audit'):
            self.assertEqual(self.request('/docs/'+name+'.md')[0],200)

    def test_posture(self):
        study = self.data['posture']
        self.assertEqual(study['checks'],7394)
        self.assertEqual(study['intersections'],{'closer':0,'wider':7394})
        self.assertEqual(study['plot']['kg'],90)
        self.assertEqual(set(study['plot']['poses']),{'closer','wider'})
        self.assertEqual(self.data['arm-reach']['total']['n'],self.data['fit']['sample_n'])

    def test_evidence_inputs(self):
        status, raw = self.request('/api/labels')
        self.assertEqual(status, 200)
        labels = json.loads(raw)
        self.assertEqual(set(labels), {'presets', 'linked_path'})
        self.assertTrue(all(len(stops) == 17 for stops in labels.values()))
        self.assertEqual(self.request('/api/labels', {'attempt': 1}, origin=self.url)[0], 403)
        opts = self.data['adjustment-shortcuts']
        self.assertEqual(opts['exampleLabels'][:3], ['D5', 'C5', 'D6'])
        self.assertEqual(self.data['box']['displaced']['cases'], 1728)
        c = self.data['clearance']
        self.assertEqual([round(m['equipment_kg'], 3) for m in c['by_mass']],
                         [m['kg'] for m in self.data['masses']])
        self.assertEqual(c['stats']['unique_scenes'], 72)
        for m in c['by_mass']:
            keys = lambda rows: {(s['height_m'], s['rise_m']) for s in rows}
            self.assertEqual(keys(m['moved']), keys(m['scenes']))
            self.assertEqual(len(m['moved']), 9)
            for s in m['moved']:
                ref = next(v for v in m['scenes'] if s['pose_index'] in v['pose_indices'])
                self.assertEqual(s['baseline_m'], ref['proxy']['distance_m'])
            self.assertEqual(sorted(i for s in m['scenes'] for i in s['pose_indices']), list(range(54)))
            self.assertEqual({(s['height_m'], s['rise_m']) for s in m['scenes']},
                             {(h, r) for h in (1.25, 1.5, 1.75) for r in (0, .025, .05)})
        self.assertEqual(self.data['lateral']['fixed']['feasible'], 0)
        self.assertEqual(self.data['lateral']['relaxed']['feasible'], 1728)
        self.assertEqual(self.data['lateral']['relative']['feasible'], 1728)
        self.assertEqual(c['displaced']['by_radius'][0]['proxy_gap_shortfall'], 96)
        self.assertEqual(self.data['body-envelope']['sample_n'], self.data['fit']['sample_n'])
        drawing = self.data['arm-width']
        self.assertEqual(drawing['frames'],3697)
        self.assertEqual([r['inside'] for r in drawing['rows']],[7394,0,0])
        self.assertEqual(self.request('/docs/arm-width.md')[0],200)
        self.assertIsNone(self.data['mass-evidence']['measuredTotalKg'])
        self.assertEqual(self.data['mass-bridge']['rows'], 107)

    def test_links_and_totals(self):
        for url in [*server.STATIC, *('/docs/' + f for f in server.SOURCES)]:
            self.assertEqual(self.request(url)[0], 200, url)
        board = self.data['board']
        self.assertTrue(all(t['source'] in ['', *server.SOURCES] for t in board['tasks']))
        self.assertEqual(len(board['tasks']), len({t['id'] for t in board['tasks']}))
        self.assertTrue(all(t['owner'] in range(len(board['roles'])) for t in board['tasks']))
        budget = self.data['budget']
        pref = self.data['budget-preferences']
        self.assertEqual(pref['preferredTotal'],budget['target'])
        self.assertEqual(pref['currency'],budget['currency'])
        self.assertTrue(pref['includesPastSpending'])
        self.assertEqual(pref['stretchTotal']-pref['preferredTotal'],1000)
        self.assertAlmostEqual(pref['stretchTotal']-budget['paid'],2583.71)
        self.assertEqual(budget['nextSpend'],0)
        self.assertEqual(self.data['weight-report'],dict(categories=9,designs=19,covered=17100,wearer=60))
        for entry in self.data['rear-start'].values():
            self.assertFalse(entry['ready'])
            self.assertEqual(len(entry['need']),4)
            self.assertGreater(entry['need'][-1],entry['height'])
        starts=self.data['high-start']
        self.assertEqual(len(starts),4)
        self.assertTrue(all(r['ready'] for r in starts))
        for kg,c in self.data['end-routes'].items():
            self.assertEqual([r['id'] for r in c['rows']],[24,30])
            self.assertEqual([r['within'][1] for r in c['rows']],[1,4])
        paths=self.data['high-paths']
        self.assertEqual(set(paths),{'300','450'})
        for kg,c in paths['450'].items():
            self.assertEqual(len(c['rows']),12)
            self.assertEqual(c['matched'],paths['300'][kg]['matched'])
            self.assertEqual(c['scenes'],100984)
        locations=self.data['pull-locations']
        self.assertEqual(locations['scenes'],100984)
        for kg,rows in locations['cases'].items():
            self.assertEqual(len(rows),30)
            self.assertEqual(rows[11]['hits'],self.data['pull-occupancy'][kg]['blocked'])
        bends=self.data['bent-support']
        self.assertEqual(len(bends['preview']),12)
        self.assertEqual([c['hits'] for c in self.data['arm-gaps'].values()],[43,56])
        for c in self.data['fixed-bends'].values():
            self.assertEqual(c['scenes'],100984)
            self.assertEqual(c['rows'][c['best']]['hits'],1184)
        self.assertAlmostEqual(self.data['turn-travel']['matched']['reference']['freeRatioMm']['median'],23.2452)
        waist=self.data['waist-route']
        self.assertEqual(waist['rear']['60']['hits'],[10763,10740,3883,201,0])
        self.assertEqual(waist['rear']['120']['scenes'],15913)
        self.assertEqual(self.data['shoulder-travel']['60']['backWithin'],dict(scenes=335, shoulder=335))
        self.assertEqual(self.data['shoulder-travel']['120']['fixed'],dict(scenes=451, shoulder=135))
        self.assertEqual(self.data['reach-paths']['60']['shoulder'],349)
        self.assertEqual(self.data['reach-paths']['120']['waist'],0)
        routes = self.data['torso-routes']
        self.assertEqual({m['part'] for m in routes['preview']['elbows-high'][1]['marks']}, {'R hand', 'R thumb'})
        self.assertEqual(set(routes['elbows']), {'60','120'})
        gaps = self.data['line-clearance']
        self.assertEqual(gaps['probes'], [25, 50, 75, 100])
        self.assertEqual(gaps['scheduled'], 70)
        self.assertEqual(gaps['cases']['60']['linked']['rows'][-1]['windows'][1], 13)
        self.assertEqual(gaps['cases']['120']['reference']['rows'][-1]['windows'][1], 1)
        equal = self.data['equal-motion']
        self.assertEqual(equal['price']['reducedPartialUsd'],2171.32)
        for kg in ['60','120']:
            straight,turn = [equal['cases'][kg][s] for s in ('0','1')]
            self.assertLess(straight['gap'],1e-5)
            self.assertGreater(turn['gap'],24)
            self.assertLess(turn['newTilt'],turn['oldTilt'])
            for k,field in [('before','oldGap'),('after','newGap')]:
                self.assertAlmostEqual(max(abs(v) for t,v in turn[k]),turn[field],places=5)
        for kg in ('60','120'):
            for s in ('0','1'):
                totals = self.data['single-motor'][kg][s]
                self.assertGreater(totals['after']['copperJ'],totals['before']['copperJ'])
                self.assertGreater(totals['after']['batteryJ'],totals['before']['batteryJ'])
        loss = self.data['descent-loss']
        comparison = self.data['limited-stop']
        self.assertEqual(comparison['limitNm'],40)
        self.assertAlmostEqual(comparison['original']['dropMm'],loss['120']['dropMm'])
        self.assertGreater(comparison['limited']['dropMm'],comparison['original']['dropMm'])
        self.assertIsNone(comparison['passed'])
        lower = self.data['lower-stop']
        self.assertEqual([r['limitNm'] for r in lower['rows']],[None,40,32])
        for r in lower['rows']:
            self.assertEqual(len(r['dropSeriesMm']),121)
            self.assertEqual(r['dropSeriesMm'][0],0)
        self.assertEqual(lower['rows'][1]['dropMm'],comparison['limited']['dropMm'])
        self.assertIsNone(lower['gridAgreement'])
        self.assertEqual(len(self.data['return-clearance']['rows']),14)
        interrupted = self.data['floor-interrupt']['rows']
        self.assertEqual([r['eventS'] for r in interrupted],[16,20])
        self.assertFalse(any(r['passed'] for r in interrupted))
        refined = self.data['floor-refine']
        self.assertEqual(refined['plan']['step'],self.data['floor-interrupt']['plan']['step']/2)
        for new,old in zip(refined['rows'],interrupted,strict=True):
            self.assertLess(new['bodyErrorJ'],old['bodyErrorJ'])
            self.assertGreater(new['bodyErrorJ'],refined['bodyLimitJ'])
        line = self.data['floor-line']
        self.assertEqual(line['original']['traceHash'],interrupted[1]['traceHash'])
        self.assertEqual(line['trial']['end']['pullN'],0)
        self.assertFalse(line['trial']['intervalWithinBound'])
        self.assertGreater(line['trial']['end']['extensionMm'],0)
        ramp = self.data['floor-ramp']
        self.assertEqual(ramp['stateHash'],line['stateHash'])
        self.assertEqual(ramp['original']['traceHash'],line['original']['traceHash'])
        self.assertGreater(ramp['faster']['closest']['gapMm'],0)
        self.assertIsNone(ramp['faster']['firstContactS'])
        late = self.data['late-floor']
        self.assertEqual(late['eventS'],ramp['eventS']+1)
        for label in ('original','faster'):
            self.assertEqual(late[label]['earlier']['start'],ramp[label]['start'])
            self.assertFalse(late[label]['passed'])
            self.assertEqual(late[label]['end']['pullN'],0)
        work = self.data['contact-work']
        self.assertEqual(work['stateHash'],late['stateHash'])
        for label,row in work['rows'].items():
            self.assertEqual(row['control']['traceHash'],late[label]['traceHash'])
            self.assertGreater(row['coupled']['end']['pullN'],0)
            self.assertEqual(row['coupled']['rejected']['proposedN'],0)
        motion = self.data['free-motion']
        self.assertEqual(motion['stateHash'],work['stateHash'])
        for label,row in motion['rows'].items():
            self.assertEqual(row['control']['traceHash'],work['rows'][label]['coupled']['traceHash'])
            self.assertTrue(row['mean']['checks']['body'])
            self.assertFalse(row['mean']['passed'])
        fine = self.data['lower-stop-fine']
        self.assertEqual(fine['dt'],lower['dt']/2)
        self.assertEqual(fine['limitNm'],lower['rows'][2]['limitNm'])
        self.assertEqual(fine['pair'] is None,fine['gridAgreement'] is None)
        self.assertEqual(set(loss),{'60','120'})
        for kg,r in loss.items():
            self.assertEqual(r['plot'][0],[0,0])
            self.assertAlmostEqual(r['plot'][-1][0],3)
            self.assertAlmostEqual(max(v for _,v in r['plot']),r['dropMm'],places=3)
            self.assertEqual(r['coarseFailed'],kg=='120')
        trip = self.data['return-trip']
        self.assertEqual(set(trip),{'60','120'})
        for kg,r in trip.items():
            self.assertEqual(r['plot'][0],[0,.5*1000,0])
            self.assertAlmostEqual(r['plot'][-1][0],r['endS'])
            self.assertAlmostEqual(r['plot'][-1][2],r['returnErrorMm'],places=2)
            self.assertEqual(r['tension']['meetsOldLimit'],kg=='120')
        guided = self.data['guided-fit']
        self.assertEqual(set(guided),{'profiles','preview','earlier'})
        earlier = guided['earlier']
        self.assertEqual(earlier['60']['stand']['floor'],1)
        self.assertEqual(earlier['60']['stand']['paths'],0)
        self.assertEqual(earlier['60']['hands-in']['direct'],2)
        self.assertEqual(earlier['60']['hands-in']['paths'],2)
        self.assertEqual(earlier['120']['elbows-high']['paths'],6)
        self.assertEqual(earlier['120']['arms-low']['beltPaths'],3)
        self.assertEqual(self.request('/guided-view.js')[0],200)
        for kg,c in guided['profiles'].items():
            self.assertEqual(guided['preview'][kg]['t'],2.2)
            self.assertEqual(len(guided['preview'][kg]['contacts']),4)
            self.assertEqual(c['arms-low']['belt'],13)
            self.assertEqual(c['arms-low']['direct'],0)
        contact = self.data['contact-fit']
        self.assertEqual(set(contact),{'motion','layouts'})
        for kg,c in contact['layouts'].items():
            self.assertEqual(set(c),{'maxDepth'})
            self.assertGreater(min(v['raw']['lowerBoundMm'][0] for v in contact['motion'][kg].values()),c['maxDepth'])
        wide = self.data['wide-contact']
        self.assertEqual(set(wide),{'pairs'})
        self.assertEqual(len(wide['pairs']),6)
        self.assertTrue(all(set(p)=={'kg','sign','passed','continuous'} for p in wide['pairs']))
        light = self.data['light-pulse-response']
        self.assertEqual(set(light),{'pairs'})
        self.assertEqual(len(light['pairs']),6)
        self.assertTrue(all(set(p)=={'kg','sign','passed'} for p in light['pairs']))
        twist = self.data['twist-response']
        self.assertEqual(twist['windows'][0]['startS'],11)
        self.assertEqual(twist['limit'],.03)
        self.assertGreater(twist['windows'][-1]['endS'],14)
        self.assertEqual(twist['early']['spin'],max(r['spin'] for r in twist['windows'][:3]))
        high = self.data['high-response']
        self.assertEqual(len(high['plots']),4)
        self.assertEqual(len(high['rows']),24)
        self.assertEqual(len(high['pairs']),12)
        for p in high['plots']:
            r, = [v for v in high['rows'] if (v['kg'],v['mode'],v['sign'],v['dt'])==
                  (p['kg'],p['mode'],1,.00025)]
            self.assertAlmostEqual(max(a for _,a in p['values']),r['peakRad'])
        raised = self.data['raised-response']
        self.assertEqual(len(raised['plots']),4)
        self.assertEqual(len(raised['rows']),24)
        self.assertEqual(sum(r['passed'] for r in raised['rows']),8)
        curves = self.data['pulse-response']['plots']
        self.assertEqual(len(curves), 4)
        self.assertTrue(all(r['values'][-1][0] > 2.5 and r['values'][-1][1] > .2 for r in curves))
        common = self.data['common-command']['rows']
        self.assertEqual(len(common), 12)
        self.assertEqual(sum(r['mission'] for r in common), 4)
        self.assertTrue(all(r['firstFaultS'] > r['referenceFaultS'] for r in common if r['sign']))
        timing = self.data['roll-timing']['rows']
        self.assertEqual(len(timing), 8)
        self.assertTrue(all(r['faultS'] < r['firstMismatchS'] and r['energyPass'] for r in timing))
        rolls = self.data['roll-response']['rows']
        self.assertEqual(len(rolls), 12)
        self.assertEqual(sum(r['firstFrameFault'] is not None for r in rolls), 8)
        pulls = self.data['central-pull']
        turns = self.data['turn-travel']
        self.assertEqual(set(pulls), set(turns['matched']))
        self.assertEqual(pulls['reference']['parallel']['directionPct']['max'], 0)
        self.assertGreater(pulls['reference']['equal']['irreducibleNmPerKn']['min'], 4)
        self.assertEqual((turns['planned'], turns['n'], turns['matched']['reference']['n']), (49, 37, 16))
        self.assertEqual(len(turns['matched']), 10)
        self.assertNotIn('cases', turns)
        prices = self.data['drive-prices']
        self.assertEqual(prices['paidUsd'], budget['paid'])
        self.assertEqual(len(prices['stock']), 6)
        self.assertEqual(prices['beforeHarnessUsd'], -91.32)
        for kg in ('60','120'):
            floor = self.data['floor-response'][kg]
            self.assertEqual((floor['stepHolds'],floor['stops']),(4,4))
            times = [17.995,18.] if kg=='60' else [17.33]
            self.assertEqual([round(v,3) for v in floor['times']],times)
        for kg in ('60','120'):
            energy = self.data['return-energy'][kg]
            self.assertAlmostEqual(energy['draw']-energy['charge'],energy['net'])
            self.assertGreater(energy['net'],0)
            self.assertAlmostEqual(sum(energy['stages'][:3]),energy['net'])
            self.assertLess(energy['stages'][1],0)
            self.assertGreater(sum(energy['stages']),0)
            self.assertGreater(energy['line'],energy['charge'])
            self.assertGreater(energy['brake'],energy['normalBrake'])
        for kg in ('60','120'):
            charge = self.data['charge-replay'][kg]
            self.assertEqual(set(charge),{'control','loss'})
            for rows in charge.values():
                self.assertEqual([v['percent'] for v in rows],[90,95,96,96.5,98,100])
                self.assertIsNone(rows[1]['time'])
                self.assertEqual(rows[2]['time'] is None,kg=='60')
                self.assertGreater(rows[-1]['missing'],60)
        for kg in ('60','120'):
            for mode in ('reference','allocated'):
                depth = self.data['shared-depth'][kg][mode]
                separate = self.data['soft-contact'][kg][mode]['separate']
                for mm in ('-2','0','2'):
                    self.assertEqual(separate[mm]['status'],'passed')
                    self.assertEqual(depth['translated'][mm]['status'],'passed')
                    self.assertGreater(depth['translated'][mm]['share'],.211)
        self.assertEqual(self.data['shared-depth']['60']['allocated']['fixed']['0']['status'],'share')
        self.assertEqual(self.data['shared-depth']['120']['reference']['fixed']['0']['status'],'separation')
        for mode in ('reference','allocated'):
            for variant in ('fixed','predicted'):
                trial = self.data['midpoint']['90'][mode][variant]
                self.assertEqual([trial[k]['status'] for k in ('-2','0','2')],['passed']*3)
            for kg in ('60','90','120'):
                start = self.data['lower-hold'][kg]['lower']
                rise = self.data['lower-ascent'][kg]['lower']
                self.assertTrue(start['continuous'] and rise['passed'])
                self.assertGreaterEqual(start['minShare'],.1)
                self.assertAlmostEqual(rise['final'],500,delta=10)
                self.assertLessEqual(rise['maxPeak'],575)
                poses = self.data['frame-fit'][kg][mode]
                self.assertTrue(all(r['direct']==0 for r in poses.values()))
                close = kg=='120' and mode=='reference'
                self.assertEqual(poses['arms-low']['belt'],12 if close else 13)
                self.assertEqual(poses['hands-in']['gap'],25.20741 if close else 31)
                self.assertIn(poses['hands-in']['earlier'],(0,1,2))
                climb = self.data['fixed-ascent'][kg][mode]
                slow = self.data['slower-climb'][kg][mode]
                self.assertTrue(slow['passed'])
                self.assertLess(slow['maxPeak'],climb['maxPeak'])
                self.assertLessEqual(slow['end'],14)
                self.assertEqual(slow['trace'][-1][0],round(slow['end']*1000))
                self.assertEqual(climb['trace'][0][0],0)
                self.assertEqual(climb['trace'][-1][0],round(climb['end']*1000))
                self.assertAlmostEqual(climb['trace'][-1][1],climb['final'],delta=.001)
                self.assertGreaterEqual(climb['maxPeak'],climb['peak'])
                self.assertGreaterEqual(climb['share'],.1)
                entry = self.data['contact-entry'][kg][mode]
                changed = self.data['entry-distance'][kg][mode]
                self.assertTrue(changed['continuous'])
                self.assertGreater(changed['minShare'],.239)
                self.assertGreater(changed['shiftMm'],0.)
                self.assertEqual(changed['peakN']>entry['peakN'],(kg,mode)==('120','reference'))
                for key in ('frame','both'):
                    option = self.data['fixed-entry'][key][kg][mode]
                    self.assertEqual(len(option['samples']),101)
                    self.assertIsNotNone(option['minShare'])
                if kg=='90':
                    self.assertEqual(self.data['fixed-entry']['frame'][kg],self.data['fixed-entry']['both'][kg])
                self.assertEqual(entry['continuous'],(kg,mode)==('120','reference'))
                self.assertTrue(entry['lateHold'])
                self.assertEqual(len(entry['samples']),101)
                self.assertLessEqual(entry['firstMs'],165)
                self.assertLessEqual(entry['peakMs'],4000)
                self.assertLessEqual(entry['peakMin'],entry['peakN'])
                self.assertGreaterEqual(entry['peakMax'],entry['peakN'])
                self.assertLessEqual(max(max(a,b) for _,a,b in entry['samples']),entry['peakN']+1e-5)
        shifts = self.data['start-shift']
        for kg in ('60','120'):
            for mode in ('reference','proportional','allocated'):
                outcomes = shifts[kg][mode]
                self.assertEqual(len(outcomes),9)
                self.assertEqual(outcomes['0'],'passed')
                self.assertEqual(outcomes['-2'],'separation' if kg=='60' else 'passed')
                self.assertEqual(outcomes['4'],'share' if kg=='60' else 'passed')
                self.assertEqual(outcomes['-4'],'passed' if kg=='120' and mode=='reference' else 'separation')
        demand = self.data['drive-window']
        self.assertEqual(len(demand['options']),6)
        self.assertAlmostEqual(demand['peakW'],101.7,1)
        self.assertAlmostEqual(demand['reverseW'],30.5,1)
        self.assertEqual([r['window'] and r['window']['overlap'] for r in demand['options']],
                         [True,False,True,True,None,None])
        soles = self.data['sole-return']
        self.assertEqual(set(soles),{'60','120'})
        for profiles in soles.values():
            self.assertEqual(len(profiles),13)
            for foot in profiles.values():
                self.assertGreater(foot['ground'],64)
                self.assertLess(foot['minimum']['stand'],0)
                self.assertGreater(foot['minimum']['left-step'],0)
                for pose,points in foot['outlines'].items():
                    self.assertAlmostEqual(min(v[1] for v in points),foot['minimum'][pose],places=4)
        light = self.data['light-gear']
        self.assertEqual(set(light),{'60','120'})
        self.assertEqual(light['120'][0]['fraction'],[1,1])
        self.assertAlmostEqual(light['120'][1]['peak'],21.3,places=3)
        self.assertEqual(light['60'][1]['fraction'],[0,0])
        self.assertEqual(len(light['60']),3)
        climb = self.data['continuous-climb']
        returns = self.data['landing-check']
        adjusted = self.data['stance-return']
        self.assertEqual(set(adjusted),{'60','90','120','hindsight','hindsight120',
                                        'second-60','second-90','second-120'})
        pickup = self.data['pickup']
        for name in ('shared','smooth','pause'):
            self.assertEqual(len(pickup[name]),12)
            for r in pickup[name]:
                self.assertIsNone(r['stop'])
                self.assertGreater(r['packJ'],0)
                self.assertTrue(.6<r['release']<1.72)
        self.assertEqual({(x['profile'],x['kg']) for x in pickup['trips']},
                         {(p,k) for p in ('short','tall') for k in (60,120)})
        for x in pickup['trips']:
            self.assertEqual((x['stop'],x['end']),(None,24))
            self.assertEqual(x['impulseNs']>5,x['kg']==120)
            self.assertLess(x['errorN'],8)
            self.assertEqual(x['massNs']<x['impulseNs'],x['kg']==120)
            self.assertEqual(x['massNs']<x['individualNs'],x['profile']=='short')
        self.assertEqual(len(self.data['fit-budget']['rows']),18)
        custom = self.data['harness-room']
        motion = self.data['split-motion']
        self.assertEqual(len(motion['runs']), 4)
        self.assertTrue(all(r['finalContact']['edge'] == 'front' for r in motion['runs']))
        split = self.data['layout-split']
        self.assertEqual(len(split['trials']), 36)
        self.assertEqual(split['ledger']['totalKg'], custom['trialKg'])
        options = self.data['brake-options']
        self.assertEqual(options['reference'], custom['examples'][0]['name'])
        self.assertEqual(len(options['examples']), 2)
        for example in options['examples']:
            self.assertEqual(set(example['costs']), set(custom['base']))
            self.assertLess(example['weights']['catalogue']['upperRoomKg'], 0)
        self.assertEqual(custom['paidUsd'],self.data['budget']['paid'])
        self.assertEqual(len(custom['examples']),4)
        self.assertIsNone(custom['completeProjectUsd'])
        self.assertEqual(custom['examples'][0]['costs']['regular']['stretchRoomUsd'],514.66)
        stop = self.data['stop-room']
        self.assertEqual([e['pairUsd'] for e in stop['examples']],[872.77,1304.83])
        self.assertIsNone(stop['verifiedStop'])
        tech = self.data['technic-budget']['rows']
        self.assertEqual(len(tech),9)
        self.assertEqual([r['withHoldingPaidUsd'] for r in tech if r['rope']=='regular'],
                         [2087.28,2262.27,2437.26])
        shapes = self.data['shape-climb']
        self.assertEqual(len(shapes),6)
        self.assertEqual({(r['kg'],r['profile']) for r in shapes},
                         {(kg,p) for kg in (60,120) for p in ('short','middle','tall')})
        for row in shapes:
            self.assertEqual(row['release']<1,(row['kg'],row['profile'])==(60,'short'))
            for name,prefix in [('one',''),('two','second-')]:
                value = row[name]
                if row['profile']=='middle':
                    baseline = adjusted[prefix+str(row['kg'])]
                    self.assertEqual(value['errorN'],baseline['pause']['maxLoadErrorN'])
                    self.assertEqual(value['airMs'],baseline['airMs'])
                    self.assertEqual(value['wallN'],baseline['wallN'])
                if value['stop'] or value['end']!=24:
                    self.assertIsNone(value['errorN'])
                else:
                    self.assertGreaterEqual(value['errorN'],0)
        for key,r in adjusted.items():
            base = returns[str(r['kg'])]
            if key.startswith('second-'):
                self.assertEqual(r['method'],'second')
                self.assertEqual(r['trace'][:229],adjusted[str(r['kg'])]['trace'][:229])
                self.assertEqual(r['airMs']>0,r['kg']==120)
            self.assertEqual([{k:x[k] for k in base['trace'][0]} for x in r['trace'][:221]],
                             base['trace'][:221])
            self.assertEqual(r['trace'][-1]['s'],r['end'])
            if not r['stop']:
                self.assertEqual(r['pause']['count'],4001)
                self.assertEqual(r['end'],24)
        self.assertEqual(set(returns),set(climb))
        for kg,r in returns.items():
            self.assertEqual(r['trace'][:121],climb[kg])
            self.assertGreater(r['end'],20)
            self.assertLess(r['trace'][-1]['gapMm'],1)
        self.assertEqual(set(climb),{'60','90','120'})
        for trace in climb.values():
            self.assertEqual(len(trace),121)
            self.assertEqual(trace[0]['riseMm'],0)
            self.assertEqual(trace[-1]['s'],12)
            self.assertGreater(trace[-1]['gapMm'],490)
        trials = self.data['drive-transfer']
        self.assertEqual(set(trials),{'speed','feedback','matched'})
        self.assertIsNone(trials['matched']['peakMm'])
        self.assertLess(trials['feedback']['peakMm'],trials['speed']['peakMm'])
        for trial in trials.values():
            self.assertEqual(len(trial['trace']),121)
            self.assertGreater(trial['trace'][-1]['gapMm'],9.)
        timed = self.data['timed-floor']
        self.assertEqual(set(timed),{'60','90','120'})
        for samples in timed.values():
            self.assertEqual(len(samples),121)
            self.assertEqual(samples[60]['s'],1.5)
            self.assertGreater(samples[60]['loadN'],0)
            self.assertGreater(samples[-1]['gapMm'],0)
        shifted = self.data['foot-response']
        self.assertEqual(len(shifted),6)
        for r in shifted:
            self.assertEqual(r['loads'],sorted(r['loads'], reverse=True))
            self.assertGreater(min(r['loads']),0)
        slipping = self.data['slip-path']
        self.assertEqual(len(slipping),45)
        self.assertEqual(sum(bool(v['duplicate']) for v in slipping),18)
        self.assertEqual(sum(v['back']>1e-6 for v in slipping),6)
        for v in slipping:
            self.assertEqual(v['payout']>0,v['mu']>=.3)
            self.assertTrue(9<v['travel']<12)
        transfer = self.data['posture-path']
        self.assertEqual(set(transfer),{'60','90','120'})
        for kg,cases in transfer.items():
            self.assertEqual(set(cases),{'short','middle','tall'})
            for sample in cases.values():
                self.assertTrue(9<sample['travel']<12)
                self.assertTrue(.25<sample['share']<.45)
                self.assertGreater(sample['firstN'],74)
                a,b,c = sample['lastN']
                self.assertLess(a,-1.39)
                self.assertAlmostEqual(b,0,places=6)
                self.assertGreater(c,1.39)
        starts = self.data['start-floor']
        self.assertEqual(set(starts),{'60','90','120'})
        for kg,shapes in starts.items():
            self.assertEqual(set(shapes),{'short','middle','tall'})
            for row in shapes.values():
                self.assertTrue(86<row['gap']<297)
                self.assertEqual(row['relaxed'],[True]*4+[kg!='60',False,False])
        ledger = self.data['nine-ledger']
        self.assertEqual((ledger['motionAh'],ledger['pricedAh']),(9,5))
        first,reuse = ledger['rows']
        self.assertAlmostEqual(first['beforeHarnessRoomKg'][0],ledger['allowance']+ledger['unassigned'],6)
        self.assertEqual(self.data['nine-donning'],dict(total=128,clear=112,both=105))
        self.assertEqual(self.data['nine-hip-joint'],dict(refined=103,bow=108))
        contact = self.data['nine-contact']
        self.assertEqual(len(contact),16)
        for kg in (60,120):
            for dt in (.00025,.0005):
                pair = {r['policy']:r for r in contact if r['kg']==kg and r['dt']==dt}
                self.assertEqual(set(pair),{'matched','slower','sampled','delayed'})
                self.assertFalse(any(r['stop'] for r in pair.values()))
                self.assertLess(pair['slower']['free'],pair['delayed']['free'])
                self.assertLess(pair['delayed']['free'],pair['matched']['free'])
                self.assertTrue(0 < pair['slower']['free'] < pair['matched']['free'] <= 60)
        motion = self.data['nine-row-motion']
        self.assertEqual(motion['radius'],10)
        self.assertEqual(len(motion['rows']),8)
        self.assertEqual({r['kg'] for r in motion['rows']},{60,120})
        self.assertNotIn('nine-row-heavy-gap',self.data)
        self.assertNotIn('nine-row-gap',self.data)
        for row in motion['rows']:
            self.assertIsNone(row['stop'])
            self.assertGreater(row['gap'],motion['radius'])
            self.assertTrue(505 < row['rise'] < 509)
            self.assertGreater(row['free'],0)
            self.assertTrue(85 < row['low'] < 100)
        bands = self.data['nine-bands-together']
        self.assertEqual((bands['drawings'],bands['misses'],bands['closer']), (64,[21,16,15,9],11))
        for group, moved, miss, passed in [('original',18,5,55), ('next',11,3,57)]:
            result = self.data['nine-row-choice'][group]['standing']
            self.assertEqual((result['gear'], result['chosen20']), (0,moved))
            self.assertEqual(result['counts']['nominal']['60'], [0,passed])
            self.assertEqual(result['counts']['allowance']['60'][0],miss)
        left = self.data['nine-remaining']
        self.assertEqual([x['chest'] for x in left['angles']], [[14,1],[1,0],[0,0]])
        self.assertEqual([x['total'] for x in left['angles']], [[21,15],[4,3],[2,2]])
        self.assertEqual((left['apart'],left['overlap'],left['waist']['alone']),(13,8,6))
        dip = self.data['nine-chest-dip']
        self.assertEqual(dip, dict(dips=[5.25,10.5], samples=1728, drawings=64, above=26, overlap=8,
                                   arm=[34,0], gear=[0,0], issues=[88,55], affected=[27,21]))
        self.assertNotIn('nine-chest-arm', self.data)
        stance = self.data['nine-depth-stance']
        self.assertEqual(stance['drawings'], 64)
        self.assertEqual(stance['shift'], 2.34375)
        for pack, failures, shorter in [('nominal', [0,7,0], [1,10,0]), ('allowance', [2,12,0], [8,23,1])]:
            cases = [stance['cases'][pack][k] for k in ('paired','60','120')]
            self.assertEqual([c['forward'] for c in cases], shorter)
            self.assertEqual([c['rows'][-1]['failed'] for c in cases], failures)
            self.assertEqual([r['gear'] for r in cases[0]['rows']], [38,5,0])
        self.assertEqual([r['clear'] for r in stance['cases']['nominal']['paired']['rows']], [16,36,37])
        self.assertNotIn('nine-depth-edge', self.data)
        survey = self.data['nine-depth-fit']
        self.assertEqual((survey['samples'], survey['drawings'], survey['newPairs']), (1728, 64, 4))
        self.assertEqual(survey['options'], [dict(gear=493, scenes=600, builds=58),
                                             dict(gear=0, scenes=180, builds=57),
                                             dict(gear=0, scenes=88, builds=27)])
        depth = self.data['nine-depth']
        self.assertEqual([r['back'] for r in depth if r['heel']<=0],[165,175])
        self.assertEqual(len(depth),7)
        self.assertTrue(all(r['loaded']>0 for r in depth))
        near = self.data['nine-near']
        self.assertEqual(len(near),16)
        self.assertEqual({(r['case'],r['dt'],r['k']) for r in near},
                         {(case,dt,k) for case in ('control','revised')
                          for dt in (.00025,.0005) for k in (1,2,3,4)})
        for r in near:
            self.assertGreater(r['deltaMm'],0)
            self.assertEqual(r['lowPercent'] is None,r['stop'] is not None)
            self.assertNotIn('events',r)
        reverse = self.data['nine-reverse']
        self.assertEqual(len(reverse),4)
        self.assertEqual({(r['case'],r['dt']) for r in reverse},
                         {(case,dt) for case in ('control','revised') for dt in (.00025,.0005)})
        for r in reverse:
            self.assertEqual(r['finalPercent'] is None, r['stop'] is not None)
            self.assertNotIn('trip',r)
        motion = self.data['nine-weighted']
        self.assertEqual(len(motion),4)
        self.assertEqual({(r['case'],r['dt']) for r in motion},
                         {(case,dt) for case in ('control','revised') for dt in (.00025,.0005)})
        for r in motion:
            self.assertGreater(r['riseMm'],500)
            self.assertEqual(r['finalPercent'] is None,r['stop'] is not None)
            self.assertNotIn('body',r)
        for study in ('nine-load','nine-pack'):
            rows = self.data[study]
            self.assertEqual(len(rows),27)
            self.assertEqual({(r['kg'],r['shape'],r['pairKg']) for r in rows},
                             {(kg,shape,pair) for kg in (60,90,120)
                              for shape in ('short','middle','tall') for pair in (7,8.46,8.56)})
            for r in rows:
                self.assertEqual(r['stop'] is None,r['checked']==201)
                self.assertEqual(r['fullShare'] is None,r['heelMm']<=0)
                self.assertNotIn('trace',r)
        power = self.data['nine-power']
        self.assertEqual((power['ratio'],power['pricedRatio'],power['combined']),(16,9,.8))
        self.assertEqual([v['kg'] for v in power['rows']],[60,90,120])
        self.assertTrue(all(4<r['seconds']<5 and 37<r['peakW']<54 for r in power['rows']))
        weights = self.data['nine-weights']
        self.assertEqual(weights['shipping'],12)
        self.assertEqual([v['pairKg'] for v in weights['alternatives']],[8.46,8.56])
        self.assertEqual(set(weights['excluded']),{'BFK458-10N','BFK458-12N','BFK458-14N'})
        self.assertTrue(all(row['brakeSource']=='catalogue' for row in ledger['rows']))
        self.assertGreater(reuse['listedNewUsd'],first['listedNewUsd'])
        returns = self.data['nine-expand']
        self.assertEqual([(v['shape'],v['kg']) for v in returns],[('tall',60),('middle',90),('short',120)])
        self.assertTrue(all(not v['stop'] and v['lateMs']>0 and .99<v['minimum']<=v['final']<=1
                            for v in returns))
        warning = self.data['nine-warning']
        self.assertEqual([bool(v['stop']) for v in warning],[True,False,False,False])
        self.assertTrue(all(len(v['drops'])==2 for v in warning))
        self.assertGreater(warning[-1]['final'],.99)
        obs = self.data['nine-observe']
        self.assertEqual(obs['readings'],10)
        self.assertTrue(.996<obs['estimates']['pitch']['final']<.998)
        self.assertTrue(.96<obs['estimates']['floor']['final']<.98)
        failed,exact,other = self.data['nine-revised']
        self.assertIsNone(failed['final'])
        self.assertTrue(failed['stop'])
        self.assertAlmostEqual(exact['final'],1,places=3)
        self.assertTrue(.85<other['final']<.87)
        both = self.data['nine-both']
        self.assertEqual([x['after'] for x in both],[8,6,20,18])
        self.assertEqual([x['added'] for x in both],[0,0,1,1])
        levels = self.data['nine-levels']
        self.assertEqual([x['remaining'] for x in levels],[x['blocked'] for x in both])
        self.assertEqual([v['blocked'] for v in levels],[436,86,786,531])
        self.assertEqual([v['remaining'] for v in levels],[20,10,31,31])
        self.assertEqual([v['same'] for v in levels],[4,0,0,20])
        radii = self.data['nine-radii']
        self.assertEqual(radii['positions'],46311)
        self.assertEqual([v['worst'] for v in radii['rows']],[6,6,10,24,62,119])
        self.assertEqual([v['radius'] for v in radii['rows'] if v['radius']>=radii['margin']],[15,20])
        spans = self.data['nine-spans']
        self.assertEqual(spans['candidates'],2401)
        self.assertEqual(spans['before'],[130,37,83,79])
        moved,kept = spans['options']
        self.assertLess(moved['margin'],-4)
        self.assertGreater(kept['margin'],13)
        self.assertEqual(kept['totals'],[1,2,6,2])
        bends = self.data['nine-bends']
        self.assertEqual([bends[k] for k in ('samples','endpoints','options')],[391,0,60])
        self.assertEqual(bends['totals'],[[207,132,247,403],[145,81,182,181],[130,37,83,79]])
        self.assertEqual(bends['both'],[[44,137],[0,79]])
        grip = self.data['nine-grip']
        self.assertEqual(grip['lower'],[0,50,231,391])
        self.assertEqual([r['shared'] for r in grip['clips']],[17778,28533])
        self.assertEqual([grip[k] for k in ('old','clear','wall','retained')],[28,26,1,0])
        elbows = self.data['nine-elbow']
        self.assertEqual((elbows['forced'],elbows['frames']),(28,13))
        self.assertEqual([(x['blocked'],x['fixed'],x['turned']) for x in elbows['layouts']],
                         [(261,71,231),(209,0,209)])
        bias = self.data['nine-bias']
        self.assertEqual([x['kg'] for x in bias],[60,120])
        for case in bias:
            self.assertEqual([x['bias'] for x in case['readings']],[-2,0,2])
            self.assertGreater(case['readings'][1]['support'],.99)
        self.assertIsNone(bias[1]['readings'][0]['support'])
        self.assertEqual(bias[1]['readings'][0]['stop'],'traction or line force')
        self.assertLess(bias[1]['readings'][2]['support'],.9)
        recovery = self.data['nine-recovery']
        self.assertGreater(recovery['recovered'],.99)
        self.assertLess(recovery['low'],.95)
        self.assertGreater(recovery['minShort'],.9)
        self.assertLess(recovery['maxShort'],1.9)
        self.assertEqual([len(trace) for trace in recovery['curves']],[21,21])
        floor = self.data['nine-floor']
        self.assertEqual([r['kg'] for r in floor['examples']],[60,120])
        for r in floor['examples']:
            self.assertGreater(r['old'],99)
            self.assertTrue(25<r['wide']<40)
        trip = self.data['nine-trip']
        self.assertEqual((trip['passed'],trip['total'],trip['shape'],trip['kg']),(4,4,'tall',60))
        self.assertLess(trip['maxError'],6)
        self.assertLess(trip['low'],-11)
        self.assertGreater(trip['step'],16)
        for i,key in enumerate(('low','step'),1):
            self.assertAlmostEqual(min(s[i] for s in trip['trace']),trip[key],places=3)
        rise = self.data['nine-rise']
        self.assertEqual((rise['total'],rise['passed'],rise['peak'],rise['final']),(4,4,558,495))
        self.assertEqual(rise['trace'][0],[0,0])
        self.assertEqual(round(rise['trace'][-1][1]),rise['final'])
        self.assertEqual(self.data['nine-hold'],dict(seconds=4,runs=22,passed=22,layouts=2,cases=9))
        self.assertEqual(self.data['nine-branch'],dict(count=9,clips=[[237,57],[24,152]]))
        self.assertEqual(self.data['nine-ends'],dict(occupied=4,width=1440,
                         clips=[[275,0],[169,19]],affected=9))
        self.assertEqual(self.data['nine-spacing'],dict(baseline=9,common=3077,
                         lines=[179,44],lower=456,eligible=[3077,3077]))
        detour = self.data['nine-detour']
        self.assertEqual((detour['clear'],detour['rear']),(9,8))
        self.assertAlmostEqual(detour['room'],1.03066)
        self.assertAlmostEqual(detour['gap'],.58937,places=5)
        self.assertEqual([len(detour['preview'][k]) for k in ['old','new','boxes']],[2,3,3])
        pull = self.data['nine-pull']
        self.assertEqual([pull[k]['paths'] for k in ('flat','stack')],[9,8])
        self.assertEqual(pull['flat']['rear'],5)
        self.assertAlmostEqual(pull['flat']['margin'],1.303,places=3)
        self.assertTrue(all(v['clear']==0 for v in pull.values()))
        split = self.data['nine-divide']
        self.assertAlmostEqual(split['upper'],38)
        self.assertLess(split['mirrored'],27)
        self.assertTrue(split['excluded'])
        self.assertEqual(split['counts'],[7,7,9,9])
        pair = self.data['nine-pair']
        self.assertEqual((pair['moments'],pair['hit'],pair['hits']),(7910,False,[False,True]))
        self.assertLess(pair['mirrored'],106)
        stops = self.data['small-stop']
        self.assertEqual([r['over150S'] for r in stops],[None,.5535,.495])
        self.assertEqual([r['completed'] for r in stops],[True,True,False])
        self.assertTrue(all(len(v['dropSeriesMm'])==25 for v in stops))
        self.assertEqual([r['total'] for r in self.data['small-brake']],[2485.34,2284.93,None])
        self.assertEqual(self.data['nine-pelvis'],dict(counts=[9,8,9],moments=330,ruledOut=True))
        self.assertEqual(self.data['nine-stagger'],dict(moments=3021,checks=8,excluded=True))
        self.assertEqual(self.data['nine-column']['bottom45'],617)
        self.assertEqual(len(self.data['nine-column']),7)
        self.assertLess(self.data['nine-height']['boundMm'],104)
        self.assertEqual(self.data['nine-height']['requiredMm'],150)
        self.assertEqual(self.data['nine-core'],846)
        clips = self.data['nine-replay']
        self.assertEqual([r['drawings'] for r in clips],[48464,54366])
        for r in clips:
            self.assertEqual(r['split']-r['cleared']+r['added'],r['extra'])
            self.assertLessEqual(r['every'],r['split'])
            self.assertLessEqual(max(r['brakes'],r['battery']),r['split'])
            self.assertGreaterEqual(r['brakes']+r['battery'],r['split'])
        front = self.data['nine-front']
        self.assertEqual(front['total'],324)
        self.assertEqual([(r['balanced']['rear'],r['affected']) for r in front['results']],[(5,0),(9,4)])
        balance = self.data['nine-balance']
        self.assertEqual(len(balance),9)
        self.assertTrue(all(130<r['flat']<r['stack']<200 for r in balance))
        recordings = self.data['nine-regression']
        self.assertEqual([(r['drawings'],r['original'],r['cleared']) for r in recordings],
                         [(48464,165,165),(54366,127,127)])
        for r in recordings:
            self.assertTrue(0<=r['newEither']<=r['drawings']-r['original'])
        shifts = self.data['nine-shift']
        self.assertEqual([(r['key'],r['recorded'],r['reference']) for r in shifts],
                         [('base',18,1),('up5',18,1),('back5',4,0),('up10',13,0),('back10',0,0)])
        for mode in ('flat','stack'):
            recorded = self.data['nine-second'][mode]
            self.assertEqual(recorded['sampled'],17)
            self.assertEqual(recorded['drawings'],recorded['sampled']+recorded['between'])
            self.assertLessEqual(recorded['missedRuns'],recorded['runs'])
            self.assertTrue(all(0<=i<9 for i in recorded['boxes']))
            clip = self.data['nine-clip'][mode]
            self.assertGreaterEqual(clip['common'],5)
            self.assertEqual(clip['sampled'],0)
            self.assertLessEqual(clip['pair'],clip['common'])
            self.assertLessEqual(clip['common'],min(clip['original'],clip['alternative']))
        self.assertEqual(self.data['nine-axes']['missed'],dict(original=23,alternative=5))
        self.assertEqual(self.data['nine-axes']['scheduled'],dict(original=8,alternative=1))
        motion = self.data['nine-motion']
        self.assertEqual(set(motion),{'missed','turn','scheduled'})
        self.assertEqual(motion['scheduled']['samples'],8606)
        self.assertEqual(motion['turn']['samples'],325)
        self.assertEqual(motion['missed']['samples'],39)
        nine = self.data['nine-boxes']
        for mode,count in [('flat',55),('stack',71)]:
            self.assertEqual(len(nine[mode]['items']),9)
            self.assertEqual(nine[mode]['samples'],221)
            self.assertEqual((nine[mode]['fixed'],nine[mode]['adjusted']),(count,1))
        boxes = self.data['box-audit']
        self.assertEqual(boxes['boxCount'],9)
        self.assertEqual(boxes['boxes']['brake']['oldFits'],[])
        self.assertEqual(boxes['boxes']['power']['oldFits'],['power'])
        self.assertNotIn('sources',boxes)
        band = self.data['band-turn']
        self.assertEqual(band['turn']['56']['byName']['R hip / R thigh']['added'],1)
        self.assertEqual(band['turn']['28']['any']['lower'],47)
        self.assertEqual(band['step']['56']['any']['lower'],0)
        turn = self.data['chest-turn']
        self.assertEqual(turn['step']['28']['n'],59)
        self.assertEqual(turn['turn']['56']['n'],1428)
        self.assertEqual(turn['turn']['56']['direct']['other'],96)
        joins = self.data['chest-entry']
        self.assertEqual(len(joins),4)
        self.assertEqual(sum(c['paired']['peakMm']['improved'] for c in joins),254)
        self.assertTrue(all(c['methods']['direct']['samples']['chest']==0 for c in joins))
        chest = self.data['panel-chest']
        self.assertEqual(set(chest), {'standard','resampled'})
        self.assertEqual(chest['standard']['uniform']['allInHeight'],61)
        self.assertEqual(chest['standard']['separate']['beyond'],31)
        self.assertEqual(chest['resampled']['separate']['beyond'],32)
        pilot = self.data['panel-pilot']
        self.assertEqual(pilot['total'],64)
        self.assertEqual(set(pilot['comparisons']),{'uniform','separate','upright'})
        self.assertNotIn('drawings',pilot)
        self.assertEqual(pilot['comparisons']['upright']['ever'],18)
        self.assertEqual(pilot['comparisons']['separate']['ever'],12)
        transfers = self.data['panel-range']
        self.assertEqual([(r['kg'],r['profile']) for r in transfers],
                         [(60,'short'),(60,'tall'),(120,'short'),(120,'tall')])
        for r in transfers:
            self.assertEqual(len(r['errors']), 13)
            self.assertLess(r['errors']['chest-broad'][0], r['errors']['chest-broad'][1])
        self.assertAlmostEqual(transfers[0]['errors']['larger-thigh'][1], 11.036865, places=5)
        waist = self.data['panel-waist']
        self.assertEqual(len(waist), 13)
        hip = waist['hip-broad']['separate']
        self.assertAlmostEqual(hip['after']['moving'], 18.778281, places=5)
        self.assertGreater(hip['after']['upright']-hip['before']['upright'], 5)
        ends = self.data['panel-ends']
        self.assertEqual(ends['exact'], {'uniform': 1, 'separate': 1})
        self.assertEqual(len(ends['drawings']), 13)
        self.assertTrue(all('panels' not in r['separate'] for r in ends['drawings']))
        proportions = self.data['panel-proportions']
        self.assertEqual(set(proportions), {'prior', 'lower'})
        for case in proportions.values():
            self.assertEqual(case['uprightChoice']['bothBetter'], 11)
            self.assertEqual(case['uprightChoice']['moving']['worse'], 1)
        scales = self.data['stance-scale']
        self.assertEqual(set(scales), {'prior', 'lower'})
        self.assertTrue(all(r['moving']['improved'] == r['upright']['worse'] == 13
                            for r in scales.values()))
        entry = self.data['entry-panels']
        self.assertEqual([r['layout'] for r in entry], ['prior', 'lower'])
        self.assertTrue(all(len(r['tiltDeg']) == 121 and r['combined']['local']['worst'] < 10
                            and r['startDominates'] == 13 for r in entry))
        replay = self.data['ascent-panels']
        self.assertEqual(replay['pairCount'],5410)
        self.assertEqual([round(x,1) for x in replay['sizes']],[62.4,63.2,63.1,63.8])
        self.assertEqual([v['kg'] for v in replay['cases']],[60,90,120])
        self.assertEqual(sum(v['count'] for v in replay['cases']),1683)
        self.assertTrue(all(v['withStanding']['local']['worst']<10 for v in replay['cases']))
        self.assertGreater(replay['control']['local']['worst'],34)
        one,back,bands,two,three = self.data['panel-split']
        self.assertEqual(one['retained'],[1.]*4)
        self.assertLess(max(bands['retained']),max(back['retained']))
        self.assertLess(max(back['retained']),max(three['retained']))
        self.assertEqual(two['retained'][1],three['retained'][1])
        self.assertEqual(len(self.data['size-choice']['prices']['rows']),9)
        spans = self.data['size-spans']
        self.assertEqual(spans['n'],5428)
        self.assertEqual(spans['sensitivity'][0]['three']['worstMm'],[493,280,155])
        self.assertEqual(spans['sensitivity'][5]['three']['ambiguous'],945)
        for kg in ('60','120'):
            low,mid,high = self.data['torso-hold'][kg]
            self.assertTrue(all(r['continuous'] for r in (low,mid,high)))
            self.assertLess(high['minShare'],mid['minShare'])
            self.assertGreater(min(low['minShare'],high['minShare']),.23)
        geared = self.data['geared-screen']
        lines = self.data['line-inventory']
        joint = self.data['joint-cost']
        self.assertEqual(joint['carriedM'],lines['availableM'])
        self.assertEqual(joint['paidUsd'],self.data['budget']['paid'])
        self.assertEqual(set(joint['rows']),{'twoShort','regular','sale'})
        self.assertIsNone(joint['totalUsd'])
        stopping = self.data['stop-cost']['options']
        self.assertIsNone(stopping['serviceExample']['prices'])
        for key,row in stopping['staticExample']['prices'].items():
            self.assertAlmostEqual(row['newUsd'],joint['rows'][key]['newUsd']+row['pairUsd'])
        self.assertEqual(lines['availableM'],50)
        for old,new in zip(geared['integrated'],lines['rows'],strict=True):
            self.assertEqual(old['seller'],new['seller'])
            self.assertAlmostEqual(old['partialKg']+.82,new['partialKg'])
            self.assertAlmostEqual(old['prices'][0]['newUsd']+209.95,new['twoStockNewUsd'])
        self.assertAlmostEqual(geared['peakNm'],22.04817,places=4)
        self.assertEqual(len(geared['integrated']),3)
        self.assertEqual(geared['integrated'][1]['prices'][0]['withPaidUsd'],1338.72)
        limits = self.data['basket-limits']
        self.assertEqual(limits['trialKg'],30)
        for old,new in zip(prices['stock'],limits['stock'],strict=True):
            for k in ('count','harness','withPaidUsd','outside'):
                self.assertEqual(old[k],new[k])
            self.assertEqual(len(new['cases']),7)
        system = self.data['system-screen']
        self.assertEqual(system['paidUsd'], budget['paid'])
        self.assertEqual(len(system['cases']), 4)
        self.assertEqual(system['cases'][0]['leftUsd'], 535.81)
        slides = self.data['slide-ranges']
        self.assertEqual(slides['simple'],3)
        self.assertEqual(len(slides['rows']),13)
        self.assertEqual(sum(v['count'] for v in slides['rows'].values()),100)
        self.assertNotIn('meshes',slides)
        movement = self.data['shift-study']
        self.assertNotIn('proof',movement)
        self.assertEqual((len(movement['excluded']),movement['total'],movement['cut']),(12,13,25))
        self.assertNotIn('short',movement['excluded'])
        light = self.data['light-balance']
        self.assertEqual(light['clear'],['short'])
        self.assertEqual(len(light['standing']),13)
        self.assertEqual([r['found'] for r in light['rows']],[9,2,9,8])
        self.assertEqual([light['standing'][k] for k in ['short','light','heavy']],[0,2,7])
        drives = self.data['drive-comparison']
        self.assertEqual(drives['trialsKg'],[20,30,40])
        self.assertEqual([r['upperGapKg'][1] for r in drives['custom']],[-5.26,-5.46])
        self.assertEqual([r['fullKg'] for r in drives['integrated']],[21.48,32.68])
        loaded = self.data['loaded-start']
        self.assertEqual(loaded['matched'],4)
        self.assertNotIn('loaded-settle',self.data)
        self.assertNotIn('loaded-fixed',self.data)
        self.assertEqual([[round(r[k]*100,2) for k in ('active','minimum','final')] for r in loaded['rows']],
                         [[3.59,0,12.24],[1.22,0,10.19]])
        packed = self.data['packed-results']
        self.assertNotIn('packed-layout',self.data)
        self.assertEqual(packed['example']['profile'],'short')
        self.assertEqual(packed['frames'],7910)
        self.assertEqual([r['solutions'] for r in packed['rows']],[9,2])
        self.assertEqual([round(r['best']*100,2) for r in packed['rows']],[12.25,10.19])
        adjust = self.data['adjust-results']
        self.assertNotIn('adjust-layout',self.data)
        self.assertEqual(adjust['overlaps'],[15820,0])
        self.assertEqual(adjust['frames'],23730)
        self.assertEqual(adjust['offsets'],dict(gear=45,limiter=8,brake=17,power=3))
        self.assertEqual([round(s*100,2) for s in adjust['shares']],[12.21,10.38])
        self.assertEqual(adjust['example']['profile'],'hip-broad')
        side = self.data['side-results']
        self.assertEqual([(r['marginMm'],r['placedKg'],round(r['shortfallMm'],2)) for r in side],
                         [(0,23.26,.05),(0,23.46,3.33),(1,23.26,1.82),(1,23.46,5.26)])
        rear = self.data['rear-results']
        self.assertEqual((rear['trials'],rear['frames'],rear['excluded']),(12,23730,5))
        self.assertEqual((rear['placed'],rear['extra']),(23.26,.74))
        self.assertAlmostEqual(rear['share'],.10411911756)
        self.assertEqual([len(group) for group in rear['items']],[11,11])
        front = self.data['front-recheck']
        self.assertEqual((front['clear'],front['tried'],front['gap'],front['frames']),(2,5,1.5,23730))
        self.assertAlmostEqual(front['limit']-front['best'],1.71873133)
        cargo = self.data['cargo-results']
        self.assertEqual(cargo['overlaps'],[2172,0])
        self.assertEqual(cargo['frames'],23730)
        self.assertEqual([len(r) for r in cargo['items']],[11,11])
        self.assertLess(cargo['best'],cargo['limit'])
        self.assertNotIn('cargo-choices',self.data)
        comparison = self.data['approach-results']
        self.assertEqual((comparison['equipment'],comparison['limit'],comparison['minimum']),(40,.575,.1))
        self.assertEqual(len(comparison['rows']),21)
        self.assertEqual({(v['kg'],v['sign']) for v in comparison['rows']},
                         {(kg,s) for kg in range(60,121,10) for s in (-1,0,1)})
        approach = self.data['approach-study']
        self.assertEqual(len(approach),4)
        self.assertEqual({(r['kg'],r['scale']) for r in approach},
                         {(60,1),(60,.9),(120,1),(120,.9)})
        for r in approach:
            self.assertGreater(len(r['trace']),100)
            self.assertAlmostEqual(max(y for _,y in r['trace']),r['peak'],delta=.0001)
        motion = self.data['traction-motion']
        self.assertEqual((motion['trial'],motion['criterion']),(40,.1))
        self.assertEqual(len(motion['rows']),12)
        self.assertEqual((motion['limit'],motion['target']),(.575,.5))
        for row in motion['rows']:
            self.assertEqual(row['peak']<=motion['limit'],row['completed'])
            self.assertGreater(row['share'],motion['criterion'])
        self.assertEqual({r['sign'] for r in motion['rows']},{-1,0,1})
        traction = self.data['traction-ledger']
        self.assertEqual(traction['archivedCalipersUsd'],budget['caliperComparison']['additional'])
        self.assertIsNone(traction['cases'][0]['installedKg'])
        comparison = budget['caliperComparison']
        self.assertAlmostEqual(comparison['qty']*comparison['unit'],comparison['additional'])
        self.assertAlmostEqual(comparison['additional']+budget['paid'],comparison['withPaid'])
        self.assertIsNone(comparison['total'])
        self.assertAlmostEqual(sum(x['paid'] for x in budget['inventory']), budget['paid'])
        self.assertAlmostEqual(budget['target'] - budget['paid'], budget['headroom'])
        self.assertEqual(self.data['fit']['sample_n'], self.data['fit']['one_size']['n'])
        self.assertEqual(len(self.data['masses']), 8)
        self.assertTrue(all(r['cases']==54 for r in self.data['masses']))
        self.assertEqual(self.data['masses'][-1]['passed'], 54)
        self.assertTrue(all(r['revised']==54 and r['revised_min']>=.1 for r in self.data['masses']))
        self.assertLess(self.data['shared']['minimum_share'], .1)
        options = self.data['cost-options']['options']
        self.assertEqual([o['subtotal'] for o in options], [155, 253, 390, 464])
        self.assertEqual([round(budget['headroom']-o['subtotal'], 2) for o in options],
                         [1428.71, 1330.71, 1193.71, 1119.71])
        self.assertIsNone(budget['total'])
        self.assertIsNone(budget['remaining'])
        for option in options:
            self.assertEqual(option['currency'], budget['currency'])
            self.assertEqual(option['scope'], 'One unoccupied drive study')
            self.assertAlmostEqual(sum(x['unit'] * x['qty'] for x in option['items']), option['subtotal'])
            self.assertIsNone(option['total'])
        for chart in self.data['coverage']['charts'].values():
            line = chart['any_size']
            self.assertEqual(line['excluded_n'] + line['unresolved_n'], self.data['fit']['sample_n'])

"""Reintegrate the published floor samples and match the original 32 m events."""
from itertools import groupby
from math import fsum, isfinite
import unittest

from scripts import nine_range_landing as study


class RangeLanding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.source = {r['dt']:r for r in study.read('project/nine-range-motion.json')['rows']}

    def test_replay_identity(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertIsNone(self.data['physicalFit'])
        self.assertIsNone(self.data['peakConverged'])
        self.assertCountEqual([r['dt'] for r in self.rows],(.00025,.0005))
        for r in self.rows:
            dt = r['dt']
            base = self.source[dt]
            self.assertEqual((base['kg'],base['planeMm'],base['availableEachM']),(120,160,16.))
            for key in ('rawHash','summary','pause'):
                self.assertEqual(r[key],base[key])
            first = base['summary']['landing']['first']
            self.assertEqual(r['firstTick'],first['tick'])
            self.assertEqual(r['floorN'][0],first['loadN'])
            self.assertAlmostEqual(r['firstTick']*dt,base['summary']['firstS'])
            self.assertEqual(len(r['floorN']),round(.5/dt))
            self.assertEqual(r['lastTick'],r['firstTick']+len(r['floorN']))
            self.assertRegex(r['floorHash'],r'^[0-9a-f]{64}$')
            self.assertTrue(all(isfinite(x) and x>=0 for x in r['floorN']))
            for event in base['events']:
                if event['s']<base['summary']['firstS']:
                    continue
                index = round(event['s']/dt)-r['firstTick']
                self.assertEqual(r['floorN'][index],event['loadN'])

    def test_terminal_sample_is_not_an_extra_step(self):
        # A large reading at the excluded end must not change any integral.
        samples = {i:[i,'stick' if f else 'free',f,f/4,3*f/4,0.,0.,f/2]
                   for i,f in enumerate((12.,0.,8.,1e6),start=10)}
        w = study.integrate(samples,.0005,10,13)
        self.assertEqual((w['peakTick'],w['peakN'],w['freeMs']),(10,12.,.5))
        self.assertEqual(w['workJ'],10.)
        self.assertAlmostEqual(w['impulseNs'],.01)
        self.assertAlmostEqual(w['rearNs'],.0025)
        self.assertAlmostEqual(w['frontNs'],.0075)

    def test_contacts_and_gaps_from_force(self):
        for r in self.rows:
            # Segment the force directly, without using the model's mode labels.
            runs, gaps = [], []
            tick = r['firstTick']
            for active,samples in groupby(r['floorN'],key=lambda force:force>0):
                samples = list(samples)
                end = tick+len(samples)
                if active:
                    runs.append((tick,end,samples))
                else:
                    gaps.append([tick,end])
                tick = end
            self.assertEqual(len(runs),3)
            self.assertEqual(gaps,r['gaps'])
            self.assertEqual(gaps,r['summary']['gaps'])
            self.assertAlmostEqual(sum(b-a for a,b in gaps)*1000*r['dt'],r['summary']['freeMs'])
            for (a,b,_),contact in zip(runs,r['contacts'],strict=True):
                self.check_interval(r,contact,a,b)
            total = fsum(x['impulseNs'] for x in r['contacts'])
            self.assertAlmostEqual(total,fsum(r['floorN'])*r['dt'],places=10)

    def check_interval(self,r,w,start,end):
        dt = r['dt']
        self.assertEqual((w['startTick'],w['endTick']),(start,end))
        self.assertTrue(start<=w['peakTick']<end)
        self.assertAlmostEqual(w['impulseNs'],w['meanN']*(end-start)*dt,places=8)
        self.assertGreaterEqual(min(w['rearNs'],w['frontNs']),0.)
        self.assertAlmostEqual(w['rearNs']+w['frontNs'],w['impulseNs'],places=8)
        zero = sum(max(0,min(end,b)-max(start,a)) for a,b in r['wallGaps'])
        self.assertAlmostEqual(w['zeroWallMs'],zero*dt*1000)
        self.assertEqual(w['minWallN']==0,zero>0)
        if end<=r['lastTick']:
            loads = r['floorN'][start-r['firstTick']:end-r['firstTick']]
            self.assertAlmostEqual(w['firstStepNs'],loads[0]*dt)
            self.assertEqual(w['peakN'],max(loads))
            self.assertEqual(w['peakTick'],start+loads.index(max(loads)))
            self.assertAlmostEqual(w['impulseNs'],fsum(loads)*dt,places=10)
            self.assertAlmostEqual(w['freeMs'],loads.count(0)*1000*dt)

    def test_cumulative_windows(self):
        for r in self.rows:
            dt,first = r['dt'],r['firstTick']
            landing = r['summary']['landing']
            windows = r['windows']
            for ms,w in zip((10,25,50,100,150,200,250,500),windows,strict=True):
                self.assertEqual(w['ms'],ms)
                self.check_interval(r,w,first,first+round(ms/1000/dt))
                if ms==50:
                    self.assertAlmostEqual(w['impulseNs'],landing['impulseNs'],places=10)
                    self.assertEqual(w['peakN'],landing['peakN'])
                    self.assertAlmostEqual(w['workJ'],landing['windowFloorWorkJ'],places=10)
                    self.assertAlmostEqual(w['freeMs']+1000*landing['freeAfterWindowS'],
                                           r['summary']['freeMs'])
            self.assertAlmostEqual(windows[-1]['freeMs'],r['summary']['freeMs'])
            width = round(.05/dt)
            self.assertEqual(len(r['bins']),5)
            for j,b in enumerate(r['bins']):
                self.check_interval(r,b,first+j*width,first+(j+1)*width)
            self.check_interval(r,r['resumed'],first+5*width,r['lastTick'])
            for key in ('impulseNs','rearNs','frontNs','workJ','freeMs'):
                self.assertAlmostEqual(fsum(b[key] for b in r['bins']),windows[-2][key],places=9)
                self.assertAlmostEqual(windows[-2][key]+r['resumed'][key],windows[-1][key],places=9)

    def test_return_and_hold(self):
        for r in self.rows:
            dt = r['dt']
            stats = self.source[dt]['stats']
            self.check_interval(r,r['toReading'],r['firstTick'],round(22/dt))
            self.assertAlmostEqual(r['toReading']['freeMs'],r['summary']['freeMs'])
            for t,w in zip((22,23),r['support'],strict=True):
                self.check_interval(r,w,round(t/dt),round((t+1)/dt))
                self.assertEqual(w['freeMs'],0.)
            intervals = [r['toReading'],*r['support']]
            peak = max(r['snapshots'][-1]['floorN'],*(w['peakN'] for w in intervals))
            self.assertEqual(peak,stats['peakReturnLoadN'])
            self.assertGreater(stats['peakReturnLoadN'],max(r['floorN']))
            hold = r['support'][1]
            self.assertTrue(stats['minHoldLoadN']<=hold['meanN']<=stats['maxHoldLoadN'])
            self.assertEqual(max(hold['peakN'],r['snapshots'][-1]['floorN']),stats['maxHoldLoadN'])

    def test_snapshots(self):
        for r in self.rows:
            dt,first = r['dt'],r['firstTick']
            original = self.source[dt]
            ticks = [first+round(ms/1000/dt) for ms in (0,50,100,150,200,250,500)]
            ticks.extend(round(t/dt) for t in (22,23,24))
            for tick,sample in zip(ticks,r['snapshots'],strict=True):
                self.assertEqual(sample['tick'],tick)
                self.assertAlmostEqual(sample['s'],tick*dt,places=10)
                modes = [e['mode'] for e in original['events'] if round(e['s']/dt)<=tick]
                self.assertEqual(sample['mode'],modes[-1])
                self.assertAlmostEqual(sample['floorN'],sample['rearN']+sample['frontN'])
                lo,hi = original['paidRangeM']
                self.assertTrue(lo<=sample['paidM']<=hi)
                if tick<r['lastTick']:
                    self.assertEqual(sample['floorN'],r['floorN'][tick-first])
            reading,_,final = r['snapshots'][-3:]
            self.assertEqual(reading['floorN'],original['reading']['loadN'])
            self.assertEqual(reading['pullN'],original['reading']['pullN'])
            self.assertAlmostEqual(1000*reading['paidM'],original['reading']['paidMm'])
            self.assertAlmostEqual(100*final['floorN']/original['events'][0]['loadN'],
                                   original['summary']['finalPercent'])

    def test_later_load_transfer(self):
        for r in self.rows:
            dt,transfer = r['dt'],r['support'][0]
            local = r['transferWindow']
            self.check_interval(r,local,round(22.75/dt),round(22.80/dt))
            self.assertEqual(local['freeMs'],0)
            changes = r['edgeChangeTicks']
            self.assertEqual(changes,sorted(set(changes)))
            self.assertTrue(transfer['startTick']<min(changes)<=max(changes)<transfer['endTick'])
            samples,peak = r['peakSamples'],transfer['peakTick']
            self.assertEqual([s['tick'] for s in samples],list(range(peak-3,peak+4)))
            self.assertEqual(samples[3]['floorN'],transfer['peakN'])
            self.assertEqual(transfer['peakN'],self.source[dt]['stats']['peakReturnLoadN'])
            previous = None
            for sample in samples:
                rear,front = sample['rearN'],sample['frontN']
                self.assertAlmostEqual(sample['floorN'],rear+front)
                self.assertGreater(sample['floorN'],0)
                current = rear>1e-7,front>1e-7
                if previous is not None:
                    self.assertEqual(current!=previous,sample['tick'] in changes)
                previous = current

    def test_zero_wall_load_precedes_the_hold(self):
        # Direct counts of consecutive zero summed wall loads in the replay.
        counts = {.00025:[99,116,84],.0005:[50,48,15]}
        for r in self.rows:
            transfer,hold = r['support']
            self.assertEqual([b-a for a,b in r['wallGaps']],counts[r['dt']])
            self.assertEqual(transfer['freeMs'],0)
            self.assertEqual(hold['zeroWallMs'],0)
            self.assertGreater(hold['minWallN'],0)
            self.assertEqual(min(hold['minWallN'],r['snapshots'][-1]['wallN']),r['pause']['minWallN'])
            previous = transfer['startTick']
            for a,b in r['wallGaps']:
                self.assertTrue(previous<a<b<transfer['endTick'])
                previous = b
            for sample in r['snapshots']+r['peakSamples']:
                zero = any(a<=sample['tick']<b for a,b in r['wallGaps'])
                self.assertEqual(sample['wallN']==0,zero)

    def test_first_sample_can_miss_the_peak(self):
        fine,coarse = sorted(self.rows,key=lambda r:r['dt'])
        self.assertEqual(fine['floorN'][1],max(fine['floorN']))
        self.assertEqual(coarse['floorN'][0],max(coarse['floorN']))
        self.assertGreater(max(fine['floorN']),1.5*max(coarse['floorN']))
        self.assertLess(abs(fine['windows'][2]['impulseNs']/coarse['windows'][2]['impulseNs']-1),.01)


if __name__=='__main__':
    unittest.main()

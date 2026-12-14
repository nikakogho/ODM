"""Offline verification of all translation exclusions and static bounds."""
from hashlib import sha256
import unittest
from scripts import pair_report as r

m = r.prior.pitch.m


class PairTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data,cls.archive = m.read(r.OUTPUT),m.read(r.PROOF)

    def test_integrity_and_coverage(self):
        self.assertEqual(self.data['sources'],r.hashes())
        self.assertEqual(self.data['proofSha'],sha256((r.ROOT/r.PROOF).read_bytes()).hexdigest())
        rows = self.archive['cases']
        self.assertEqual([(v['group'],v['scale']) for v in rows],
                         [(k,s) for k in (2,1,7) for s in (1.,.95,.90)]+[(8,1.),(9,1.)])
        self.assertEqual([v['total'] for v in rows],[0,378,6685,0,0,148,0,264,847,29,29])
        for v,summary in zip(rows,self.data['groups'],strict=True):
            self.assertEqual(v['total'],summary['total'])
            for t in v['orientations']:
                self.assertEqual(r.proof.encode(r.proof.decode(t['runs'])),t['runs'])
            rest = r.proof.survivors(v)
            self.assertEqual(len(rest),summary['unresolved'])
            if v['group']==7 and v['scale']==.9:
                self.assertEqual(len(rest),108)
                self.assertEqual(r.verify_core(self.data['battery']['core'],rest),191)
                with self.assertRaises(ValueError):
                    r.verify_core(self.data['battery']['core'],[dict(rest[0],high=[0,67,146])])
            else:
                self.assertFalse(rest)

    def test_one_change_at_a_time(self):
        prev = m.read(r.prior.OUTPUT)
        for key in (1,2,7):
            for name in ('five','ten'):
                before = r.prior.mixed(prev['cases']['wide'],prev['cases'][name],[key])
                actual = r.capped(prev['cases'],name,key,{})
                self.assertEqual((actual['kg'],actual['y']),(before['kg'],before['y']))
                for x,y in zip(actual['z'],before['z'],strict=True):
                    self.assertAlmostEqual(x,y,places=10)
        b = self.data['battery']
        self.assertEqual(b['clear'],{'28':7927,'56':7927})
        self.assertEqual(self.data['balance'],r.balance(b['motorUpperMm'],b['upperMm']))
        rows = [v for v in prev['sensitivity'] if v['groups'][0] not in (1,2,7)]+self.data['balance']
        self.assertEqual(len(rows),18)
        self.assertTrue(all(len(v['limits'])==2 for v in rows))
        self.assertGreater(min(t['shortfallMm'] for v in rows for t in v['limits']),2.54)
        for v in self.data['balance']:
            self.assertGreater(min(t['shortfallMm'] for t in r.prior.limits(v['box'],320)[:2]),2.54)

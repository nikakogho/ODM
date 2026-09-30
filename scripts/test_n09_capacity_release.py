import unittest
from dataclasses import replace, asdict
from unittest.mock import patch
import numpy as np
from scripts import n05_supported as fixture, n09_capacity_release as release


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=fixture.initial(backend='reference')

    def root(self):
        m,e,s,fixed,_=self.fixture
        s=replace(s,modes=(2,0),drive=replace(s.drive,mode='brake',isolated=True))
        _,mobility,incidence,acc,target=release.a.h.system(m,s.drive,e,fixed)
        row=release.a.h.modes.fixed_mode(mobility,incidence.T@acc-target,
            np.eye(2),np.ones(2),np.zeros((2,2)),np.array([0.,145.]),
            np.array([0.,145.]),np.zeros(2),s.modes)
        return m,e,s,fixed,(0.,abs(float(row['forces'][1])))

    def test_exact_root_changes_only_mode_selection(self):
        m,e,s,fixed,caps=self.root();before=asdict(s)
        selected=release.select(m,e,s,'brake_capacity',caps,fixed)
        self.assertEqual(selected[0],2);self.assertIn(selected[1],(-1,1))
        self.assertEqual(asdict(s),before)
        release.a.h.fixed_check(m,s.drive,caps,selected,e,fixed)

    def test_not_an_arbitrary_override(self):
        m,e,s,fixed,caps=self.root()
        for cap in (caps[1]*1.1,caps[1]*.9,0.):
            with self.assertRaises(ValueError):release.select(m,e,s,'brake_capacity',(0.,cap),fixed)
        with self.assertRaises(ValueError):release.select(m,e,s,'brake_zero_slip',caps,fixed)
        with self.assertRaises(ValueError):release.select(m,e,replace(s,modes=(2,1)),'brake_capacity',caps,fixed)
        v=list(s.drive.v);v[6]=1e-4
        with self.assertRaises(ValueError):release.select(m,e,replace(s,drive=replace(s.drive,v=tuple(v))),'brake_capacity',caps,fixed)

    def test_adapter_uses_root_selection_without_hidden_hop(self):
        from scripts import n05_stiff_interval as stiff
        m,e,s,fixed,caps=self.root();captured={}
        class StopHere(Exception):pass
        def interval(model,state,**kwargs):
            captured['state']=state;raise StopHere
        with patch.object(stiff.a.d,'interval',side_effect=interval):
            with self.assertRaises(StopHere):
                stiff.advance(m,e,s,.001,fixed=fixed,clutch_capacity=0.,
                    brake_capacity=caps[1],isolated=True,capacity_release='brake_capacity')
        d=captured['state']
        self.assertEqual(d.q,s.drive.q);self.assertEqual(d.v,s.drive.v)
        self.assertEqual(d.time,s.drive.time);self.assertEqual(d.circuit,s.drive.circuit)
        self.assertEqual(d.mode,'free')


if __name__=='__main__':unittest.main()

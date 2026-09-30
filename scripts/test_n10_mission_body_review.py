import json,unittest
import numpy as np
from work import n10_mission_body_review as r
from work import n10_current_package_mission as inputs


class BodyReviewTests(unittest.TestCase):
    def test_rotation_metric(self):
        self.assertAlmostEqual(r.angle(np.eye(3)),0.)
        self.assertAlmostEqual(r.angle(r.a.w.rotation(np.array([0.,.3,0.]))[0]),np.degrees(.3))

    def test_common_translation_does_not_change_overlap(self):
        doc=json.loads(inputs.decision.PACKAGE.read_bytes());old=json.loads(inputs.decision.GEOMETRY.read_bytes())
        c,_,_=inputs.prepare(doc,old);c=c['input'];prepared=r.geometry(c);m,q,*_=prepared;n=m.mechanical.size
        row=dict(time=0.,phase='slack',q=q.tolist(),straps=[],person_travel_m=0.,fixed_coordinates=[0],support_N={'carrier':0.,'person':0.})
        a=r.frame(c,prepared,row);q=q.copy();q[:3]+=[2.,-3.,4.];q[n-8:n-5]+=[2.,-3.,4.];row['q']=q.tolist()
        b=r.frame(c,prepared,row)
        self.assertEqual([x['component'] for x in a['overlaps']],[x['component'] for x in b['overlaps']])
        self.assertAlmostEqual(a['person_rotation_change_deg'],0.)
        self.assertAlmostEqual(a['carrier_rotation_change_deg'],0.,places=5)

    def test_separating_axis_reference(self):
        I=np.eye(3);h=np.ones(3)
        self.assertAlmostEqual(r.separation(np.zeros(3),I,h,np.array([3.,0.,0.]),I,h),1.)
        self.assertAlmostEqual(r.separation(np.zeros(3),I,h,np.array([1.,0.,0.]),I,h),-1.)

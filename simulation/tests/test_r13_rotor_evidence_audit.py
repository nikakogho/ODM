import unittest
from simulation.scripts.audit_r13_rotor_campaign import row_status,comparison


class RotorEvidenceAuditTests(unittest.TestCase):
    def row(self):
        return {'failure':None,'restart_exact':True,'duration':.01,'amplitude_Nm':5.,'angle':.01,'omega':1.,'trace':[
            {'time':.01,'omega_rad_s':1.,'maximum_displacement_m':.001,'heat_J':.01,'shaft_work_J':.1,'energy_closure_J':0.,'quadrature_J':0.}]}

    def test_partial_row_cannot_be_compared(self):
        a=self.row(); a['trace']=[]
        self.assertFalse(comparison(a,self.row())['passed'])

    def test_large_quadrature_error_is_not_physical_closure(self):
        a=self.row(); a['trace'][0].update(energy_closure_J=32.,quadrature_J=32.)
        status=row_status(a); self.assertTrue(status['bookkeeping_identity']); self.assertFalse(status['physical_energy_closure'])

    def test_wrong_final_time_rejected(self):
        a=self.row(); a['trace'][0]['time']=.009
        self.assertFalse(row_status(a)['complete'])

    def test_negative_heat_increment_rejected(self):
        a=self.row(); a['trace'][0]['heat_J']=-.1
        self.assertFalse(row_status(a)['passive'])

    def test_identical_valid_results_pass(self):
        self.assertTrue(comparison(self.row(),self.row())['passed'])


if __name__=='__main__': unittest.main()

import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from walklab.data import Panel,synthetic
from walklab.protocol import Protocol,ROOT
from walklab.research import development,holdout,load_selection,intervals

class ResearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=tempfile.TemporaryDirectory();cls.panel=synthetic();cls.protocol=Protocol.load(ROOT/'protocol-demo.json');cls.report,cls.selection=development(cls.panel,cls.protocol,cls.base.name)
    @classmethod
    def tearDownClass(cls):cls.base.cleanup()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)
        for name in ('selection.json','development.json'):shutil.copy(Path(self.base.name)/name,self.path/name)
    def tearDown(self):self.tmp.cleanup()
    def test_development_selection_and_holdout_repeat_ledger(self):
        scores=[t['mean_daily_difference'] for t in self.report['trials']];self.assertEqual(self.selection['selected_index'],int(np.argmax(scores)))
        a=holdout(self.panel,self.protocol,self.path/'selection.json',self.path,self.path/'ledger.db')
        b=holdout(self.panel,self.protocol,self.path/'selection.json',self.path,self.path/'ledger.db')
        self.assertEqual(a['models'],b['models']);self.assertEqual(a['prior_local_overlapping_holdout_attempts'],0);self.assertEqual(b['prior_local_overlapping_holdout_attempts'],1)
        self.assertEqual(set(a['models']),{'ridge','equal_weight','inverse_vol'});self.assertTrue(a['historical_test']);self.assertEqual(a['identity']['source_kind'],'synthetic')
        values=[row['models']['ridge']['total_return'] for row in a['cost_sensitivity']]
        self.assertTrue(all(x>=y for x,y in zip(values,values[1:])))
    def test_changed_selection_data_code_and_report_are_rejected(self):
        original=(self.path/'selection.json').read_text();d=json.loads(original);d['parameters']['alpha']=999;(self.path/'selection.json').write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError,'seal'):load_selection(self.path/'selection.json',self.panel,self.protocol)
        (self.path/'selection.json').write_text(original)
        changed=self.panel.returns.copy();changed[-1,0]+=.001;other=Panel(self.panel.dates,self.panel.names,changed,self.panel.rf,self.panel.provenance)
        with self.assertRaisesRegex(ValueError,'identity'):load_selection(self.path/'selection.json',other,self.protocol)
        with patch('walklab.research.code_fingerprint',return_value='changed'):
            with self.assertRaisesRegex(ValueError,'identity'):load_selection(self.path/'selection.json',self.panel,self.protocol)
        (self.path/'development.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'Development report'):load_selection(self.path/'selection.json',self.panel,self.protocol)
    def test_initial_holdout_decision_cannot_precede_selection_completion(self):
        value=self.protocol.data();value['holdout_start']='2021-07-01';bad=Protocol.parse(value)
        with self.assertRaisesRegex(ValueError,'embargo'):intervals(self.panel,bad)
    def test_refit_trace_never_uses_an_unfinished_label(self):
        targets=json.loads((Path(self.base.name)/'development-targets.json').read_text())
        for candidate in targets.values():
            for refit in candidate['refits']:
                self.assertLessEqual(refit['last_label'],refit['decision']);self.assertLess(refit['feature_end'],refit['last_label'])
            for row in candidate['records']:self.assertLess(row['decision_date'],row['execution_date']);self.assertLess(row['execution_date'],row['first_return_date'])

if __name__=='__main__':unittest.main()

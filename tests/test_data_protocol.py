import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
import numpy as np
from walklab.data import NAMES,Panel,industry_rows,factor_rows,member,read_csv,synthetic
from walklab.protocol import Protocol,strict_json

class DataTests(unittest.TestCase):
    def test_section_units_and_exact_calendar_values(self):
        text='Notes\n Average Value Weighted Returns -- Daily\n,'+','.join(NAMES)+'\n20200102,'+','.join(['1.25']*10)+'\n20200103,'+','.join(['-0.50']*10)+'\n\nAverage Equal Weighted Returns -- Daily\n'
        values=industry_rows(text,'2020-01-01','2020-12-31');self.assertEqual(values['2020-01-02'],[.0125]*10)
        factors='Notes\n,Mkt-RF,SMB,HML,RF\n20200102,1,2,3,0.01\n20200103,1,2,3,0.02\n\nAnnual\n'
        self.assertEqual(factor_rows(factors,'2020-01-01','2020-12-31'),{'2020-01-02':.0001,'2020-01-03':.0002})
        with self.assertRaises(ValueError):industry_rows(text.replace('1.25','-99.99',1),'2020-01-01','2020-12-31')
        with self.assertRaises(ValueError):industry_rows(text.replace('Value Weighted','Equal Weighted'),'2020-01-01','2020-12-31')
    def test_panel_and_csv_reject_nonfinite_order_and_width(self):
        p=synthetic(end='2020-02-28');self.assertEqual(read_csv(p.csv()).fingerprint(),p.fingerprint())
        for value in [float('nan'),float('inf'),-1.]:
            r=p.returns.copy();r[0,0]=value
            with self.assertRaises(ValueError):Panel(p.dates,p.names,r,p.rf,{})
        with self.assertRaises(ValueError):Panel(tuple(reversed(p.dates)),p.names,p.returns,p.rf,{})
        with self.assertRaises(ValueError):read_csv('date,RF,A,B\n2020-01-01,0,0\n')
        with self.assertRaises(ValueError):Panel(p.dates,('RF',*p.names[1:]),p.returns,p.rf,{})
    def test_bounded_zip_requires_single_csv(self):
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:z.writestr('one.csv','date,RF,A,B\n')
        text,metadata=member(stream.getvalue());self.assertIn('date,RF',text);self.assertEqual(metadata['member'],'one.csv')
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:z.writestr('a.csv','a');z.writestr('b.csv','b')
        with self.assertRaises(ValueError):member(stream.getvalue())

class ProtocolTests(unittest.TestCase):
    def test_protocol_identity_and_invalid_settings(self):
        p=Protocol.load();self.assertEqual(len(p.candidates()),9);self.assertEqual(p.fingerprint(),Protocol.parse(p.data()).fingerprint())
        for field,value in [('version',True),('decision_lag',1),('top_k',True),('primary_cost_bps',float('nan')),('refit','daily'),('holdout_start','2010-01-01'),('ridge_alphas',[0]),('training_windows',[252,252])]:
            d=p.data();d[field]=value
            with self.subTest(field=field),self.assertRaises((ValueError,TypeError)):Protocol.parse(d)
        with self.assertRaises(ValueError):strict_json('{"name":1,"name":2}')
        with self.assertRaises(ValueError):strict_json('{"bad":NaN}')

if __name__=='__main__':unittest.main()

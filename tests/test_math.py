import unittest
import numpy as np
from walklab.data import Panel,synthetic
from walklab.features import build
from walklab.model import Predictor,fit_ridge,top_weights,capped_inverse_vol
from walklab.portfolio import cost_fraction,backtest
from walklab.statistics import stationary_indices,paired_interval,newey_west,joint_max_diagnostic

class CausalityTests(unittest.TestCase):
    def test_future_feature_and_label_mutations_do_not_change_a_decision(self):
        panel=synthetic(end='2021-12-31');features=build(panel);d=300
        changed=panel.returns.copy();changed[d+1:]*=-.8
        other=Panel(panel.dates,panel.names,changed,panel.rf,panel.provenance)
        changed_features=build(other)
        np.testing.assert_array_equal(features.values[:d+1],changed_features.values[:d+1])
        left=Predictor(panel,features,126,1.);right=Predictor(other,changed_features,126,1.)
        np.testing.assert_allclose(left.predict(d),right.predict(d),atol=1e-14)
        self.assertLessEqual(left.trace[0]['last_label'],panel.dates[d]);self.assertEqual(left.trace[0]['feature_end'],panel.dates[d-2])
        with self.assertRaises(ValueError):left.predict(d-1)
    def test_training_scaling_matches_only_its_completed_label_window(self):
        panel=synthetic();features=build(panel);p=Predictor(panel,features,63,.1);p.predict(250)
        expected=features.values[186:249].reshape(630,-1).mean(axis=0)
        np.testing.assert_allclose(p.model.mean,expected)
        self.assertEqual(p.trace[0]['training_examples'],630)
    def test_ridge_matches_augmented_least_squares(self):
        rng=np.random.default_rng(12);x=rng.normal(size=(100,4));x[:,3]=7;y=x@np.array([.3,-.2,.5,0])+rng.normal(0,.1,100)
        fit=fit_ridge(x,y,2.);z=(x-fit.mean)/fit.scale
        design=np.column_stack([np.ones(len(x)),z]);penalty=np.column_stack([np.zeros(4),np.sqrt(2.)*np.eye(4)])
        expected=np.linalg.lstsq(np.vstack([design,penalty]),np.r_[y,np.zeros(4)],rcond=None)[0]
        np.testing.assert_allclose(fit.predict(x),design@expected,atol=1e-12)
    def test_allocations_are_bounded_and_ties_are_stable(self):
        np.testing.assert_allclose(top_weights(np.zeros(4),('D','B','C','A'),2),[0,.5,0,.5])
        w=capped_inverse_vol([0.,.1,.2,.3,.4],1/3)
        self.assertAlmostEqual(w.sum(),1);self.assertLessEqual(w.max(),1/3+1e-12);self.assertGreaterEqual(w.min(),0)

class AccountingTests(unittest.TestCase):
    def test_initial_entry_and_postcost_targets_are_self_financing(self):
        c,t=cost_fraction([0,0],[.4,.6],.01);self.assertAlmostEqual(c,.01/1.01,places=14);self.assertAlmostEqual(c,.01*t,places=14)
        c,t=cost_fraction([.9,.1],[.1,.9],.01)
        cash_released=1-np.array([.1,.9]).sum()*(1-c)
        self.assertAlmostEqual(cash_released,c,places=14);self.assertAlmostEqual(c,.01*t,places=14)
    def test_vector_ledger_matches_independent_units_and_bisection(self):
        rng=np.random.default_rng(5);returns=rng.normal(0,.02,(12,3));dates=tuple(f'2020-01-{i+1:02}' for i in range(12));p=Panel(dates,('A','B','C'),returns,np.zeros(12),{})
        records=[dict(execution=1,decision=0,target=[.6,.3,.1]),dict(execution=5,decision=4,target=[.1,.2,.7]),dict(execution=9,decision=8,target=[.4,.4,.2])]
        schedule=dict(kind='test',records=records,prediction_rmse=None,forecast_cells=0);actual=backtest(p,2,11,schedule,50)
        prices=np.ones(3);units=np.zeros(3);cash=1.;by={r['execution']:r for r in records};expected=[];fees=[]
        def rebalance(target):
            nonlocal units,cash
            wealth=float(units@prices+cash);lo=0.;hi=.02*wealth
            for _ in range(100):
                fee=(lo+hi)/2;desired=np.array(target)*(wealth-fee)/prices;charge=.005*float(np.abs(desired-units)@prices)
                if fee<charge:lo=fee
                else:hi=fee
            fee=(lo+hi)/2;units=np.array(target)*(wealth-fee)/prices;cash=0.;fees.append(fee)
        rebalance(by[1]['target'])
        for d in range(2,12):
            prices*=1+returns[d]
            if d in by:rebalance(by[d]['target'])
            expected.append(float(units@prices+cash))
        np.testing.assert_allclose(actual['equity'],expected,atol=1e-13);self.assertAlmostEqual(actual['costs'].sum(),sum(fees),places=13)
    def test_drift_is_not_daily_constant_weighting(self):
        p=Panel(tuple(f'2020-01-{i+1:02}' for i in range(4)),('A','B'),[[0,0],[0,0],[.1,0],[-.1,0]],[0]*4,{})
        s=dict(kind='test',records=[dict(execution=1,decision=0,target=[.5,.5])],prediction_rmse=None,forecast_cells=0)
        result=backtest(p,2,3,s,0);self.assertAlmostEqual(result['equity'][-1],.995);self.assertNotAlmostEqual(result['equity'][-1],1.05*.95)
        with self.assertRaises(ValueError):backtest(p,1,3,s,0)

class StatisticsTests(unittest.TestCase):
    def test_paired_bootstrap_preserves_exact_difference_and_seed(self):
        x=np.linspace(-.02,.03,100);a=paired_interval(x+.001,x,draws=99,block=10)
        np.testing.assert_allclose(a['annualized_interval'],[.252,.252],atol=1e-12)
        np.testing.assert_array_equal(stationary_indices(100,99,10,42),stationary_indices(100,99,10,42))
    def test_joint_diagnostic_preserves_duplicate_candidate_dependence(self):
        x=np.random.default_rng(1).normal(.001,.01,(150,1));one=joint_max_diagnostic(x,99,10);two=joint_max_diagnostic(np.repeat(x,2,axis=1),99,10)
        self.assertEqual(one['p_value'],two['p_value']);self.assertEqual(joint_max_diagnostic(-np.ones((100,3)),99,10)['p_value'],1.)
    def test_hac_lag_zero_matches_iid_formula_and_dependence_changes_it(self):
        x=np.sin(np.arange(200)/9);iid=newey_west(x,0);hac=newey_west(x,20)
        self.assertAlmostEqual(iid['standard_error_daily'],float(x.std(ddof=0)/np.sqrt(len(x))),places=14);self.assertGreater(hac['standard_error_daily'],iid['standard_error_daily'])

if __name__=='__main__':unittest.main()

"""Delayed allocations, drifted holdings, and self-financing proportional costs."""
import numpy as np
from walklab.model import Predictor,top_weights,capped_inverse_vol


def schedule(panel,features,protocol,start,end,kind='ridge',parameters=None):
    if start<2 or end>=len(panel.dates) or protocol.top_k>len(panel.names):raise ValueError('Invalid portfolio interval')
    predictor=Predictor(panel,features,**parameters) if kind=='ridge' and parameters else None
    if kind not in ('ridge','equal_weight','inverse_vol') or kind=='ridge' and predictor is None:raise ValueError('Unknown strategy or missing ridge parameters')
    records=[]
    for execution in range(start-1,end,protocol.rebalance_every):
        decision=execution-1
        if kind=='ridge':
            scores=predictor.predict(decision);target=top_weights(scores,panel.names,protocol.top_k)
        elif kind=='equal_weight':scores=None;target=np.full(len(panel.names),1/len(panel.names))
        else:scores=None;target=capped_inverse_vol(features.values[decision,:,4],1/protocol.top_k)
        records.append(dict(execution=execution,decision=decision,decision_date=panel.dates[decision],execution_date=panel.dates[execution],first_return_date=panel.dates[execution+1],target=target.tolist(),prediction=scores.tolist() if scores is not None else None))
    return dict(kind=kind,parameters=parameters,records=records,refits=predictor.trace if predictor else [],prediction_rmse=None,forecast_cells=0)


def cost_fraction(before,target,rate):
    before=np.asarray(before,float);target=np.asarray(target,float)
    if before.shape!=target.shape or before.ndim!=1 or not np.isfinite(before).all() or not np.isfinite(target).all() or (before<0).any() or (target<0).any() or before.sum()>1+1e-10 or not np.isclose(target.sum(),1.,atol=1e-10,rtol=0) or not np.isfinite(rate) or not 0<=rate<=.01:raise ValueError('Invalid cost/allocation inputs')
    cost=0.
    for _ in range(50):
        turnover=float(np.abs(target*(1-cost)-before).sum());updated=rate*turnover
        if abs(updated-cost)<1e-15:cost=updated;break
        cost=updated
    turnover=float(np.abs(target*(1-cost)-before).sum())
    if abs(cost-rate*turnover)>1e-12:raise ValueError('Transaction cost fixed point did not converge')
    return cost,turnover


def backtest(panel,start,end,allocations,cost_bps):
    if not 0<=cost_bps<=100 or not np.isfinite(cost_bps):raise ValueError('Costs must be finite 0–100 bps')
    if not 2<=start<=end<len(panel.dates):raise ValueError('Invalid backtest interval')
    rate=cost_bps/10000;records=allocations['records'];by_execution={r['execution']:r for r in records}
    if len(by_execution)!=len(records) or start-1 not in by_execution:raise ValueError('Schedule needs unique execution dates and an initial allocation')
    m=len(panel.names)
    for row in records:
        target=np.asarray(row['target'],float)
        if not start-1<=row['execution']<end or row['decision']!=row['execution']-1 or target.shape!=(m,) or not np.isfinite(target).all() or (target<0).any() or not np.isclose(target.sum(),1,atol=1e-10,rtol=0):raise ValueError('Schedule violates timing or long-only constraints')
    weights=np.asarray(by_execution[start-1]['target'],float)
    entry,entry_turnover=cost_fraction(np.zeros(m),weights,rate)
    equity=1-entry;previous=1.;net=[];gross=[];curve=[];turnovers=[];costs=[];trades=[]
    trades.append(dict(execution=panel.dates[start-1],decision=panel.dates[start-2],initial=True,fee=entry,turnover=entry_turnover))
    for k in range(start,end+1):
        market_return=float(weights@panel.returns[k]);pre_equity=equity*(1+market_return)
        if not np.isfinite(pre_equity) or pre_equity<=0:raise ValueError('Nonpositive/nonfinite portfolio equity')
        drifted=weights*(1+panel.returns[k])/(1+market_return)
        fee=entry if k==start else 0.;dollars_traded=entry_turnover if k==start else 0.
        if k in by_execution:
            row=by_execution[k];target=np.asarray(row['target'],float);fraction,turnover=cost_fraction(drifted,target,rate)
            fee+=pre_equity*fraction;dollars_traded+=pre_equity*turnover;equity=pre_equity*(1-fraction);weights=target
            trades.append(dict(execution=panel.dates[k],decision=panel.dates[k-1],initial=False,fee=pre_equity*fraction,turnover=turnover))
        else:equity=pre_equity;weights=drifted
        net.append(equity/previous-1);gross.append(market_return);curve.append(equity);turnovers.append(dollars_traded/previous);costs.append(fee);previous=equity
    return dict(kind=allocations['kind'],cost_bps=cost_bps,dates=list(panel.dates[start:end+1]),net=np.asarray(net),gross=np.asarray(gross),equity=np.asarray(curve),turnover=np.asarray(turnovers),costs=np.asarray(costs),trades=trades,entry_cost=entry,prediction_rmse=allocations['prediction_rmse'],forecast_cells=allocations['forecast_cells'])


def metrics(result,rf,annualization=252):
    net=np.asarray(result['net']);rf=np.asarray(rf)
    if rf.shape!=net.shape or len(net)<2 or not np.isfinite(net).all() or (net<=-1).any():raise ValueError('Invalid return metrics inputs')
    excess=net-rf;std=float(excess.std(ddof=1));curve=np.r_[1.,result['equity']];drawdown=curve/np.maximum.accumulate(curve)-1
    return dict(observations=len(net),start=result['dates'][0],end=result['dates'][-1],total_return=float(result['equity'][-1]-1),annualized_geometric_return=float(np.expm1(np.log1p(net).mean()*annualization)),annualized_excess_mean=float(excess.mean()*annualization),annualized_excess_volatility=std*np.sqrt(annualization),sharpe=float(excess.mean()/std*np.sqrt(annualization)) if std>1e-15 else None,max_drawdown=float(-drawdown.min()),annualized_one_way_turnover=float(result['turnover'].mean()*annualization),total_cost_initial_nav=float(result['costs'].sum()),entry_cost=result['entry_cost'],prediction_rmse=result['prediction_rmse'],forecast_cells=result['forecast_cells'])

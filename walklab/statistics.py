"""Dependence-aware diagnostics with common-date resampling and explicit scope."""
import numpy as np


def stationary_indices(n,draws,block,seed):
    if type(n) is not int or n<3 or type(draws) is not int or not 1<=draws<=1999 or type(block) is not int or not 1<=block<=n:raise ValueError('Invalid stationary-bootstrap dimensions')
    rng=np.random.default_rng(seed);out=np.empty((draws,n),dtype=np.int32);out[:,0]=rng.integers(n,size=draws)
    for column in range(1,n):
        restart=rng.random(draws)<1/block
        out[:,column]=np.where(restart,rng.integers(n,size=draws),(out[:,column-1]+1)%n)
    return out


def paired_interval(strategy,benchmark,draws=499,block=20,seed=42,annualization=252):
    a=np.asarray(strategy,float);b=np.asarray(benchmark,float)
    if a.ndim!=1 or a.shape!=b.shape or len(a)<3 or not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError('Paired returns require aligned finite vectors')
    difference=a-b;indices=stationary_indices(len(a),draws,block,seed);means=difference[indices].mean(axis=1)
    low,high=np.quantile(means,[.025,.975])
    return dict(method='paired stationary-bootstrap percentile interval',expected_block=block,draws=draws,seed=seed,observations=len(a),annualized_arithmetic_difference=float(difference.mean()*annualization),confidence=.95,annualized_interval=[float(low*annualization),float(high*annualization)],assumption='Approximate weak stationarity/dependence; historical conditional uncertainty, not future-return bounds.')


def newey_west(difference,lags=20,annualization=252):
    x=np.asarray(difference,float)
    if x.ndim!=1 or len(x)<3 or not np.isfinite(x).all() or type(lags) is not int or lags<0:raise ValueError('Invalid HAC inputs')
    n=len(x);q=min(lags,n-1);center=x-x.mean();long_run=float(center@center/n)
    for lag in range(1,q+1):long_run+=2*(1-lag/(q+1))*float(center[lag:]@center[:-lag]/n)
    se=float(np.sqrt(max(0,long_run)/n));mu=float(x.mean());z=1.959963984540054
    return dict(method='Newey-West Bartlett HAC normal interval',lags=q,observations=n,standard_error_daily=se,annualized_arithmetic_difference=mu*annualization,confidence=.95,annualized_interval=[(mu-z*se)*annualization,(mu+z*se)*annualization],assumption='Asymptotic normal mean inference under weak dependence; no guarantee under regime shifts.')


def joint_max_diagnostic(differences,draws=499,block=20,seed=42):
    x=np.asarray(differences,float)
    if x.ndim!=2 or x.shape[0]<3 or not 1<=x.shape[1]<=12 or not np.isfinite(x).all():raise ValueError('Expected finite date-by-candidate return differences')
    n,k=x.shape;means=x.mean(axis=0);indices=stationary_indices(n,draws,block,seed)
    observed=float(np.sqrt(n)*max(0,float(means.max())))
    centered_means=np.column_stack([x[:,j][indices].mean(axis=1)-means[j] for j in range(k)])
    bootstrap=np.sqrt(n)*np.maximum(0,centered_means.max(axis=1))
    p=(1+int(np.count_nonzero(bootstrap>=observed-1e-15)))/(draws+1)
    return dict(method='centered stationary-bootstrap maximum-mean diagnostic',candidates=k,observations=n,observed_statistic=observed,p_value=p,draws=draws,expected_block=block,seed=seed,scope='Only the predeclared candidate family and benchmark; inspired by White (2000), not a claim of full formal implementation or universal data-snooping correction.',assumption='Common-date resampling preserves cross-candidate dependence. Weak stationarity and model-estimation conditions may fail; prospective performance remains unknown.')
